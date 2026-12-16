from django.urls import path
from .views import RoomGroupListView, RoomGroupDetailView, RoomGroupCreateView, GameDetailView, GameCreateView, RoomCreateView, RoomDetailView, RoomListView
from .views import room_list_data, delete_game, delete_room, delete_group, group_options, review_group_application, group_member_remove, rename_group, rename_room

from .gameplay import computer_move, engine_analysis, engine_lease, engine_start, game_claim_draw, game_move
from .review_views import game_review, group_game_review
from .replay_views import game_replay
from .group_share_views import (
    group_game_comment_avatar, group_game_comments, group_game_replay, group_shared_games, share_group_game,
    withdraw_group_game,
)
from .group_chat import group_chat, group_chat_avatar, group_chat_image
from .weekly_oracle_views import weekly_oracle
from .challenge_views import (
    challenge_answer, challenge_delete, challenge_group, challenge_history, challenge_home, challenge_play, challenge_start,
    room_trial_create, room_trials,
)

app_name = "chess"
urlpatterns = [
    path("challenges/", challenge_home, name="challenge-home"),
    path("challenges/start/", challenge_start, name="challenge-start"),
    path("group/<int:group_id>/challenges/", challenge_group, name="challenge-group"),
    path("challenges/<uuid:challenge_id>/", challenge_play, name="challenge-play"),
    path("challenges/<uuid:challenge_id>/history/", challenge_history, name="challenge-history"),
    path("challenges/<uuid:challenge_id>/delete/", challenge_delete, name="challenge-delete"),
    path("challenges/<uuid:challenge_id>/questions/<int:number>/answer/", challenge_answer, name="challenge-answer"),
    path('api/rooms/', room_list_data, name='room-list-data'),
    path('api/groups/', group_options, name='group-options'),
    path('api/groups/<int:group_id>/rooms/', room_list_data, name='group-room-list-data'),
    path('api/rooms/<int:room_id>/delete/', delete_room, name='room-delete'),
    path('api/groups/<int:group_id>/rooms/<int:room_id>/delete/', delete_room, name='group-room-delete'),
    path('api/groups/<int:group_id>/delete/', delete_group, name='group-delete'),
    path("group/", RoomGroupListView.as_view(), name="group-list"),
    path("group/<int:group_id>/", RoomGroupDetailView.as_view(), name="group-detail"),
    path("group/<int:group_id>/rename/", rename_group, name="group-rename"),
    path("group/<int:group_id>/oracle-weeks/<str:week>/", weekly_oracle, name="weekly-oracle"),
    path("group/<int:group_id>/chat/", group_chat, name="group-chat"),
    path("group/<int:group_id>/chat/<int:message_id>/image/", group_chat_image, name="group-chat-image"),
    path("group/<int:group_id>/chat/<int:message_id>/avatar/", group_chat_avatar, name="group-chat-avatar"),
    path("group/<int:group_id>/shared-games/", group_shared_games, name="group-shared-games"),
    path("group/<int:group_id>/shared-games/<int:share_id>/", group_game_replay, name="group-game-replay"),
    path("group/<int:group_id>/shared-games/<int:share_id>/comments/", group_game_comments, name="group-game-comments"),
    path("group/<int:group_id>/shared-games/<int:share_id>/comments/<int:comment_id>/avatar/",
         group_game_comment_avatar, name="group-game-comment-avatar"),
    path("group/<int:group_id>/shared-games/<int:share_id>/review/", group_game_review, name="group-game-review"),
    path("group/<int:group_id>/shared-games/<int:share_id>/withdraw/",
         withdraw_group_game, name="group-game-withdraw"),
    path("group/<int:group_id>/rooms/create/", RoomCreateView.as_view(), name="group-room-create"),
    path("group/<int:group_id>/applications/<int:application_id>/review/",
         review_group_application, name="group-application-review"),
    path("group/<int:group_id>/members/<int:application_id>/remove/", group_member_remove, name="group-member-remove"),
    path("groups/create/", RoomGroupCreateView.as_view(), name="group-create"),
    path("games/<int:game_id>/claim-draw/", game_claim_draw, name="game-claim-draw"),
    path("games/<int:game_id>/engine/start/", engine_start, name="game-engine-start"),
    path("games/<int:game_id>/engine/lease/", engine_lease, name="game-engine-lease"),
    path("games/<int:game_id>/engine/analysis/", engine_analysis, name="game-engine-analysis"),
    path("games/<int:game_id>/engine/move/", computer_move, name="game-computer-move"),
    path("games/<int:game_id>/move/", game_move, name="game-move"),
    path("games/<int:game_id>/review/", game_review, name="game-review"),
    path("games/<int:game_id>/replay/", game_replay, name="game-replay"),
    path("games/<int:game_id>/share/", share_group_game, name="game-share"),
    path("games/<int:game_id>/delete/", delete_game, name="game-delete"),
    path("games/<int:game_id>/", GameDetailView.as_view(), name="game-detail"),
    path("rooms/", RoomListView.as_view(), name="room-list"),
    path("rooms/create/", RoomCreateView.as_view(), name="room-create"),
    path("rooms/<int:room_id>/", RoomDetailView.as_view(), name="room-detail"),
    path("rooms/<int:room_id>/rename/", rename_room, name="room-rename"),
    path("rooms/<int:room_id>/trials/", room_trials, name="room-trials"),
    path("rooms/<int:room_id>/trials/create/", room_trial_create, name="room-trial-create"),
    path("rooms/<int:room_id>/games/create/", GameCreateView.as_view(), name="game-create"),
]
