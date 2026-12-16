import uuid
from secrets import choice
from django.conf import settings
from django.db import models
from django.utils import timezone

STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"


class SpecialRule(models.Model):
    code = models.SlugField(max_length=30, unique=True, verbose_name="規則代碼")
    name = models.CharField(max_length=50, unique=True, verbose_name="規則名稱")
    order = models.PositiveSmallIntegerField(default=0, verbose_name="排序")

    class Meta:
        verbose_name = "特殊規則"
        verbose_name_plural = "特殊規則"
        ordering = ("order", "id")

    def __str__(self):
        return self.name


GROUP_CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
GROUP_CODE_LENGTH = 12
ROOM_CODE_LENGTH = 12


def _new_code(length):
    return "".join(choice(GROUP_CODE_ALPHABET) for _ in range(length))


def new_group_code():
    return _new_code(GROUP_CODE_LENGTH)


def new_room_code():
    return _new_code(ROOM_CODE_LENGTH)


class RoomGroup(models.Model):
    name = models.CharField(max_length=100, verbose_name="群組名稱")
    join_code = models.CharField(
        max_length=GROUP_CODE_LENGTH, unique=True, editable=False, default=new_group_code,
    )
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chess_groups", verbose_name="建立者")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")

    class Meta:
        verbose_name = "群組"
        verbose_name_plural = "群組"
        ordering = ("name", "id")
        constraints = [
            models.UniqueConstraint(fields=("owner", "name"), name="unique_chess_group_owner_name"),
            models.CheckConstraint(condition=~models.Q(join_code=""), name="chess_group_code_required"),
        ]

    def __str__(self):
        return self.name


class GroupApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "待審核"
        APPROVED = "approved", "已批准"
        REJECTED = "rejected", "已拒絕"
        REMOVED = "removed", "已移除"

    group = models.ForeignKey(RoomGroup, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chess_group_applications",
    )
    status = models.CharField(max_length=8, choices=Status, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("group", "applicant"),
                condition=models.Q(status__in=("pending", "approved")),
                name="chess_unique_active_group_application",
            ),
        ]


class RoomQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(access_revoked_at__isnull=True)


class Room(models.Model):
    objects = RoomQuerySet.as_manager()
    group = models.ForeignKey(RoomGroup, null=True, blank=True, on_delete=models.SET_NULL, related_name="rooms", verbose_name="所屬群組")
    special_rules = models.ManyToManyField(SpecialRule, blank=True, related_name="rooms", verbose_name="特殊規則", help_text="可複選，也可以全部不選。")
    name = models.CharField(max_length=100, verbose_name="房間名稱")
    code = models.CharField(
        max_length=ROOM_CODE_LENGTH, unique=True, editable=False, default=new_room_code, verbose_name="房間代碼",
    )
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name="owned_rooms", verbose_name="建立者")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    access_revoked_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "分析房間"
        verbose_name_plural = "分析房間"
        ordering = ("-created_at",)

    def __str__(self):
        return self.name


def new_game_code():
    return uuid.uuid4().hex[:16]


class GameQuerySet(models.QuerySet):
    def visible(self):
        return self.filter(access_revoked_at__isnull=True, room__access_revoked_at__isnull=True)


class Game(models.Model):
    objects = GameQuerySet.as_manager()
    name = models.CharField(max_length=100, default="未命名對局", verbose_name="對局名稱")
    code = models.SlugField(max_length=32, unique=True, default=new_game_code, verbose_name="對局代碼")
    class Color(models.TextChoices):
        WHITE = "white", "白方"
        BLACK = "black", "黑方"

    class Mode(models.TextChoices):
        BOTH = "both", "控制雙方"
        COMPUTER = "computer", "與電腦對弈"
        MANUAL = "manual", "純手動對弈（僅賽後分析）"

    class Strength(models.TextChoices):
        BEGINNER = "beginner", "初級"
        INTERMEDIATE = "intermediate", "中級"
        MAXIMUM = "maximum", "最高"

    class Status(models.TextChoices):
        ONGOING = "ongoing", "進行中"
        FINISHED = "finished", "已結束"
        LEGACY = "legacy", "舊資料（尚無棋譜）"

    class Result(models.TextChoices):
        UNFINISHED = "*", "未定"
        WHITE_WIN = "1-0", "白方勝"
        BLACK_WIN = "0-1", "黑方勝"
        DRAW = "1/2-1/2", "和棋"

    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="games", verbose_name="所屬房間")
    date = models.DateField(default=timezone.localdate, verbose_name="對局日期")
    player_color = models.CharField(max_length=5, choices=Color.choices, default=Color.WHITE, blank=True, verbose_name="我方顏色")
    mode = models.CharField(max_length=20, choices=Mode.choices, default=Mode.BOTH, verbose_name="對局模式")
    computer_strength = models.CharField(max_length=12, choices=Strength.choices, null=True, blank=True, verbose_name="Stockfish 棋力")
    moves = models.JSONField(default=list, blank=True)
    history_fen = models.CharField(max_length=100, default=STARTING_FEN)
    initial_fen = models.CharField(max_length=100, default=STARTING_FEN, blank=True, verbose_name="起始局面 FEN")
    current_fen = models.CharField(max_length=100, default=STARTING_FEN, blank=True, verbose_name="目前局面 FEN")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ONGOING, verbose_name="對局狀態")
    result = models.CharField(max_length=7, choices=Result.choices, default=Result.UNFINISHED, verbose_name="對局結果")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    access_revoked_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "西洋棋對局"
        verbose_name_plural = "西洋棋對局"
        ordering = ("-date", "-created_at")

    def __str__(self):
        return f"{self.name}｜{self.code}"

    @property
    def uses_stockfish(self):
        return self.mode in (self.Mode.BOTH, self.Mode.COMPUTER)


class GroupGameShare(models.Model):
    group = models.ForeignKey(RoomGroup, on_delete=models.CASCADE, related_name="game_shares")
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="group_shares")
    sharer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chess_game_shares")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("group", "game"), name="chess_unique_group_game_share"),
        ]
        indexes = [
            models.Index(fields=("group", "-created_at", "-id"), name="chess_share_group_recent_idx"),
        ]


class GroupGameComment(models.Model):
    share = models.ForeignKey(GroupGameShare, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    request_id = models.UUIDField()
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("share", "author", "request_id"), name="group_game_comment_request_unique"),
        ]
        indexes = [models.Index(fields=("share", "id"), name="group_game_comment_history_idx")]


class GroupChatMessage(models.Model):
    group = models.ForeignKey(RoomGroup, on_delete=models.CASCADE, related_name="chat_messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    request_id = models.UUIDField()
    text = models.TextField(blank=True)
    image_key = models.CharField(max_length=140, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("group", "author", "request_id"), name="group_chat_request_unique"),
        ]
        indexes = [models.Index(fields=("group", "id"), name="group_chat_history_idx")]


class GroupChatImageDeletion(models.Model):
    image_key = models.CharField(max_length=140, unique=True)


class GameReview(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "等待分析"
        RUNNING = "running", "分析中"
        COMPLETE = "complete", "分析完成"
        RETRY = "retry", "可重試"
        INVALID = "invalid", "棋譜無法分析"

    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="reviews")
    fingerprint = models.CharField(max_length=64)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.RETRY)
    attempt = models.UUIDField(null=True)
    expires_at = models.DateTimeField(null=True)
    points = models.JSONField(default=dict)
    assessments = models.JSONField(default=dict)
    key_moves = models.JSONField(default=list)
    key_moves_complete = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("game", "fingerprint"), name="unique_game_review_fingerprint"),
        ]


class Challenge(models.Model):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    host = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    group = models.ForeignKey(RoomGroup, on_delete=models.SET_NULL, null=True, blank=True)
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True, related_name="trials")
    name = models.CharField(max_length=100, blank=True)
    reveal_at = models.DateTimeField(null=True, blank=True)
    scoring_version = models.CharField(max_length=64)
    engine_settings = models.JSONField(default=dict)
    invitation_key = models.UUIDField(null=True, editable=False)
    standings = models.JSONField(null=True, editable=False)
    settled_at = models.DateTimeField(null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=("group", "-created_at"), name="chess_challenge_group_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(group__isnull=True) | models.Q(reveal_at__isnull=False),
                name="chess_challenge_group_reveal",
            ),
            models.UniqueConstraint(fields=("group", "host", "invitation_key"), name="group_trial_request_unique"),
        ]


class ChallengeInvitee(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="invitees")
    player = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("challenge", "player"), name="group_trial_invitee_unique"),
        ]


class GroupTrialEmail(models.Model):
    class Kind(models.TextChoices):
        INVITATION = "invitation"
        REMINDER = "reminder"
        WEEKLY = "weekly"

    group = models.ForeignKey(RoomGroup, on_delete=models.CASCADE)
    challenge = models.ForeignKey(Challenge, null=True, on_delete=models.CASCADE)
    week_start = models.DateField(null=True)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=10, choices=Kind)
    due_at = models.DateTimeField(db_index=True)
    started_at = models.DateTimeField(null=True)
    finished_at = models.DateTimeField(null=True)
    delivery_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    sent = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("challenge", "recipient", "kind"), name="group_trial_mail_unique"),
            models.UniqueConstraint(fields=("group", "week_start", "recipient"), name="group_weekly_mail_unique"),
            models.CheckConstraint(
                condition=(
                    models.Q(challenge__isnull=True, week_start__isnull=False, kind="weekly")
                    | models.Q(challenge__isnull=False, week_start__isnull=True, kind__in=("invitation", "reminder"))
                ),
                name="group_trial_mail_target",
            ),
        ]


class WeeklyOracleBoard(models.Model):
    group = models.ForeignKey(RoomGroup, on_delete=models.CASCADE, related_name="oracle_weeks")
    starts_on = models.DateField()
    standings = models.JSONField(null=True, editable=False)
    trial_count = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("group", "starts_on"), name="weekly_oracle_group_start_unique"),
        ]
        indexes = [
            models.Index(fields=("starts_on",), condition=models.Q(standings__isnull=True), name="weekly_oracle_pending_idx"),
        ]


class ChallengeQuestion(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="questions")
    number = models.PositiveSmallIntegerField()
    position_key = models.CharField(max_length=64)
    history_fen = models.CharField(max_length=100)
    history_moves = models.JSONField()
    solution = models.JSONField()

    class Meta:
        ordering = ("number",)
        constraints = [
            models.UniqueConstraint(fields=("challenge", "number"), name="chess_challenge_question_no"),
            models.UniqueConstraint(fields=("challenge", "position_key"), name="chess_challenge_pos_key"),
            models.CheckConstraint(condition=models.Q(number__range=(1, 5)), name="chess_challenge_question_range"),
        ]


class ChallengeAnswer(models.Model):
    question = models.ForeignKey(ChallengeQuestion, on_delete=models.CASCADE, related_name="answers")
    player = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    move = models.CharField(max_length=5)
    score = models.PositiveSmallIntegerField(null=True)
    feedback = models.JSONField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("question", "player"), name="chess_challenge_one_answer"),
            models.CheckConstraint(condition=models.Q(score__range=(0, 20)), name="chess_challenge_score_range"),
            models.CheckConstraint(
                condition=models.Q(score__isnull=True, feedback__isnull=True)
                | models.Q(score__isnull=False, feedback__isnull=False),
                name="chess_challenge_complete_score",
            ),
        ]


class ChallengeAnalysis(models.Model):
    key = models.CharField(max_length=64, unique=True)
    history_fen = models.CharField(max_length=100)
    history_moves = models.JSONField()
    engine_settings = models.JSONField()
    move = models.CharField(max_length=5, blank=True)
    result = models.JSONField(null=True)
    expires_at = models.DateTimeField(null=True)
    attempt = models.UUIDField(null=True)

    class Meta:
        indexes = [models.Index(fields=("expires_at", "id"), condition=models.Q(result__isnull=True),
                                name="chess_challenge_pending_idx")]


class ChallengePoolPosition(models.Model):
    source = models.ForeignKey(Game, on_delete=models.CASCADE)
    analysis = models.ForeignKey(ChallengeAnalysis, on_delete=models.CASCADE)
    position_key = models.CharField(max_length=64, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("source", "analysis"), name="chess_challenge_pool_source"),
        ]
