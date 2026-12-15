from django import forms

from .group_membership import groups_for_player
from .models import GROUP_CODE_ALPHABET, GROUP_CODE_LENGTH, Game, Room, RoomGroup


class RoomForm(forms.ModelForm):
    def __init__(self, *args, user=None, group=None, **kwargs):
        super().__init__(*args, **kwargs)
        if group is not None:
            del self.fields["group"]
        else:
            field = self.fields["group"]
            field.queryset = groups_for_player(user) if user and user.is_authenticated else RoomGroup.objects.none()
            field.empty_label = "無"


    class Meta:
        model = Room
        fields = ("name", "code", "group")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "例如：義大利開局練習"}),
            "code": forms.TextInput(attrs={"placeholder": "例如：opening01"}),
        }
        error_messages = {"code": {"unique": "這個房間代碼已被使用，請改用其他代碼。"}}


class GameForm(forms.ModelForm):
    mode = forms.ChoiceField(
        label="對局模式", choices=Game.Mode.choices, widget=forms.RadioSelect,
        initial=Game.Mode.BOTH, required=False,
    )
    computer_strength = forms.ChoiceField(
        label="Stockfish 棋力", choices=Game.Strength.choices,
        initial=Game.Strength.BEGINNER, required=False,
    )

    def clean_mode(self):
        return self.cleaned_data["mode"] or Game.Mode.BOTH

    def clean(self):
        cleaned = super().clean()
        if "computer_strength" in cleaned:
            cleaned["computer_strength"] = (
                cleaned["computer_strength"] or Game.Strength.BEGINNER
                if cleaned.get("mode") == Game.Mode.COMPUTER else None
            )
        return cleaned

    class Meta:
        model = Game
        fields = ("name", "mode", "player_color", "computer_strength")
        widgets = {"player_color": forms.RadioSelect(), "name": forms.TextInput(attrs={"placeholder": "例如：義大利開局練習"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].initial = None
        self.fields["player_color"].required = True
        self.fields["player_color"].choices = Game.Color.choices


class RoomGroupForm(forms.ModelForm):
    class Meta:
        model = RoomGroup
        fields = ("name",)
        widgets = {"name": forms.TextInput(attrs={"placeholder": "例如：開局練習小組"})}


class GroupJoinForm(forms.Form):
    join_code = forms.CharField(
        label="群組代碼",
        widget=forms.TextInput(attrs={
            "autocomplete": "off", "spellcheck": "false", "autocapitalize": "characters",
            "class": "min-w-0 w-full rounded-lg border theme-border theme-surface px-3 py-2 font-mono",
        }),
    )

    def clean_join_code(self):
        code = self.cleaned_data["join_code"]
        if len(code) != GROUP_CODE_LENGTH or not code.isascii() or any(
            character not in GROUP_CODE_ALPHABET for character in code.upper()
        ):
            raise forms.ValidationError("找不到這個群組代碼。")
        return code.upper()
