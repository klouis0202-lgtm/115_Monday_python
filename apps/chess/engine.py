import atexit
import threading
import time
import uuid
from dataclasses import dataclass

import chess.engine


class EngineError(Exception):
    pass


@dataclass
class EngineLease:
    engine: chess.engine.SimpleEngine
    expires_at: float
    analyzing: bool = False


class EngineManager:
    def __init__(self, limit=4, lease_seconds=45):
        self.limit = limit
        self.lease_seconds = lease_seconds
        self.engines = {}
        self.lock = threading.RLock()
        self.timer = None
        atexit.register(self.close_all)

    def start(self, path):
        with self.lock:
            self._expire()
            if len(self.engines) >= self.limit:
                raise EngineError('capacity')
            try:
                engine = chess.engine.SimpleEngine.popen_uci(path, timeout=5)
                engine.ping()
            except (OSError, chess.engine.EngineError, TimeoutError) as exc:
                if 'engine' in locals():
                    engine.close()
                raise EngineError('startup_failed') from exc
            token = uuid.uuid4().hex
            self.engines[token] = EngineLease(engine, time.monotonic() + self.lease_seconds)
            self._schedule()
            return token

    def _schedule(self):
        if self.timer is None:
            self.timer = threading.Timer(5, self._cleanup)
            self.timer.daemon = True
            self.timer.start()

    def _cleanup(self):
        with self.lock:
            self.timer = None
            self._expire()
            if self.engines:
                self._schedule()

    def _expire(self):
        for token, lease in list(self.engines.items()):
            if lease.expires_at <= time.monotonic():
                self.stop(token)

    def renew(self, token):
        with self.lock:
            self._expire()
            lease = self.engines.get(token)
            if lease is None:
                return False
            lease.expires_at = time.monotonic() + self.lease_seconds
            return True

    def analyse(self, token, board, seconds, *, root_moves=None, multipv=None):
        def analyse_position(engine):
            options = {} if root_moves is None else {'root_moves': root_moves}
            if multipv is not None:
                options['multipv'] = multipv
            return engine.analyse(
                board, chess.engine.Limit(time=seconds), info=chess.engine.INFO_SCORE | chess.engine.INFO_PV,
                **options,
            )

        return self._search(token, analyse_position)

    def analyse_exact(self, token, board, seconds, *, root_moves=None, multipv=None):
        """Retain exact scores from completed search depths, even if time ends on a bound."""
        def analyse_position(engine):
            by_depth = {}
            with engine.analysis(
                board, chess.engine.Limit(time=seconds), root_moves=root_moves, multipv=multipv,
                info=chess.engine.INFO_SCORE | chess.engine.INFO_PV,
            ) as stream:
                for info in stream:
                    if (info.get("pv") and "score" in info and "depth" in info
                            and not info.get("lowerbound") and not info.get("upperbound")):
                        by_depth.setdefault(info["depth"], {})[info.get("multipv", 1)] = info
            count = multipv or 1
            partial = []
            for depth in sorted(by_depth, reverse=True):
                lines = by_depth[depth]
                if len(lines) == count and 1 in lines:
                    full = [lines[rank] for rank in sorted(lines)]
                    return full if multipv else full[0]
                if 1 in lines and not partial:
                    partial = [lines[rank] for rank in sorted(lines)]
            if multipv:
                return partial
            return {}

        return self._search(token, analyse_position)

    def play(self, token, board, seconds, strength):
        def play_position(engine):
            skill = engine.options.get('Skill Level')
            limit_strength = engine.options.get('UCI_LimitStrength')
            if (
                skill is None or skill.type != 'spin' or skill.min is None or skill.max is None
                or skill.max - skill.min < 2 or limit_strength is None or limit_strength.type != 'check'
            ):
                raise EngineError('strength_unavailable')

            levels = {
                'beginner': skill.min,
                'intermediate': (skill.min + skill.max) // 2,
                'maximum': skill.max,
            }
            if strength not in levels:
                raise EngineError('strength_unavailable')

            return engine.play(
                board, chess.engine.Limit(time=seconds),
                options={'Skill Level': levels[strength], 'UCI_LimitStrength': False},
            ).move

        return self._search(token, play_position)

    def _search(self, token, search):
        with self.lock:
            self._expire()
            lease = self.engines.get(token)
            if lease is None:
                raise EngineError('invalid_lease')
            if lease.analyzing:
                raise EngineError('analysis_busy')
            lease.analyzing = True

        # Search without the manager lock. Closing SimpleEngine interrupts an active search.
        try:
            result = search(lease.engine)
        except TimeoutError as exc:
            self.stop(token)
            raise EngineError('analysis_timeout') from exc
        except chess.engine.EngineTerminatedError as exc:
            self.stop(token)
            raise EngineError('engine_exited') from exc
        except (OSError, chess.engine.EngineError) as exc:
            self.stop(token)
            raise EngineError('analysis_failed') from exc
        finally:
            with self.lock:
                lease.analyzing = False

        with self.lock:
            self._expire()
            if token not in self.engines:
                raise EngineError('invalid_lease')
        return result

    def stop(self, token):
        with self.lock:
            entry = self.engines.pop(token, None)
            if entry:
                entry.engine.close()
            return bool(entry)

    def close_all(self):
        with self.lock:
            if self.timer:
                self.timer.cancel()
                self.timer = None
            for token in list(self.engines):
                self.stop(token)


manager = EngineManager()
