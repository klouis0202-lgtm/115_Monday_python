from django.urls import path
from .views import RoomGroupListView, RoomGroupDetailView, RoomGroupCreateView, GameDetailView, GameCreateView, RoomCreateView, RoomDetailView, RoomListView
from .views import room_list_data, delete_room, delete_group, group_options

app_name = "chess"
urlpatterns = [
    path('api/rooms/', room_list_data, name='room-list-data'),
    path('api/groups/', group_options, name='group-options'),
    path('api/groups/<int:group_id>/rooms/', room_list_data, name='group-room-list-data'),
    path('api/rooms/<int:room_id>/delete/', delete_room, name='room-delete'),
    path('api/groups/<int:group_id>/delete/', delete_group, name='group-delete'),
    path("group/", RoomGroupListView.as_view(), name="group-list"),
    path("group/<int:group_id>/", RoomGroupDetailView.as_view(), name="group-detail"),
    path("groups/create/", RoomGroupCreateView.as_view(), name="group-create"),
    path("games/<int:game_id>/", GameDetailView.as_view(), name="game-detail"),
    path("rooms/", RoomListView.as_view(), name="room-list"),
    path("rooms/create/", RoomCreateView.as_view(), name="room-create"),
    path("rooms/<int:room_id>/", RoomDetailView.as_view(), name="room-detail"),
    path("rooms/<int:room_id>/games/create/", GameCreateView.as_view(), name="game-create"),
]
