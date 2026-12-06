from django import forms

from .display_names import validate_public_display_name
from .models import UserProfile


class ProfileSignupForm(forms.Form):
    display_name = forms.CharField(
        max_length=50,
        label="顯示名稱",
        help_text="這個名稱會顯示在ChessOracle中。",
    )

    def signup(self, request, user):
        UserProfile.objects.create(
            user=user,
            display_name=self.cleaned_data["display_name"],
        )


class DisplayNameForm(forms.Form):
    display_name = forms.CharField(
        max_length=UserProfile._meta.get_field("display_name").max_length,
        required=False,
        label="公開顯示名稱",
        help_text="留空時使用系統提供的玩家名稱。",
    )

    def __init__(self, *args, private_username, **kwargs):
        super().__init__(*args, **kwargs)
        self.private_username = private_username

    def clean_display_name(self):
        name = self.cleaned_data["display_name"]
        validate_public_display_name(name, private_username=self.private_username)
        return name
