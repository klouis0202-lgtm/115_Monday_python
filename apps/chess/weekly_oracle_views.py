from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .group_membership import groups_for_player
from .weekly_oracle import WEEK, settled_trial_results, week_start, week_trials, weekly_standings


def board_context(group, starts_on, *, current=False):
    if current:
        trials = settled_trial_results(week_trials(group, starts_on))
        standings = weekly_standings(trials)
    else:
        stored = group.oracle_weeks.filter(starts_on=starts_on).first()
        standings = stored.standings if stored else []
    return {
        "current": current,
        "starts_on": starts_on,
        "ends_on": starts_on + WEEK - timedelta(days=1),
        "standings": standings,
        "state": "pending" if standings is None else ("results" if standings else "empty"),
    }


def current_week_context(group):
    starts_on = week_start(timezone.now())
    previous = group.oracle_weeks.filter(starts_on__lt=starts_on).order_by("-starts_on").first()
    return {
        "weekly_board": board_context(group, starts_on, current=True),
        "previous_week": previous.starts_on.isoformat() if previous else None,
    }


@never_cache
@login_required
@require_safe
def weekly_oracle(request, group_id, week):
    group = get_object_or_404(groups_for_player(request.user), pk=group_id)
    try:
        starts_on = date.fromisoformat(week)
    except ValueError as error:
        raise Http404 from error
    current = week_start(timezone.now())
    if starts_on.isoformat() != week or starts_on.weekday() != 6 or starts_on > current:
        raise Http404
    return render(request, "chess/weekly_oracle.html", {
        "group": group, "weekly_board": board_context(group, starts_on, current=starts_on == current),
    })
