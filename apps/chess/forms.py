from django import forms
from .models import Game, Room, RoomGroup


class RoomForm(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].queryset = RoomGroup.objects.filter(owner=user) if user and user.is_authenticated else RoomGroup.objects.none()
        self.fields["group"].empty_label = "無"


    class Meta:
        model = Room
        fields = ("name", "code", "group", "special_rules")
        widgets = {
            "special_rules": forms.CheckboxSelectMultiple(),
            "name": forms.TextInput(attrs={"placeholder": "例如：義大利開局練習"}),
            "code": forms.TextInput(attrs={"placeholder": "例如：opening01"}),
        }
        error_messages = {"code": {"unique": "這個房間代碼已被使用，請改用其他代碼。"}}


class ModeRadio(forms.RadioSelect):
    def create_option(self, name, value, *args, **kwargs):
        option = super().create_option(name, value, *args, **kwargs)
        if value == "computer_black":
            option["attrs"]["disabled"] = True
        return option


class GameForm(forms.ModelForm):
    mode = forms.ChoiceField(label="對局模式", choices=[("both", "控制雙方"), ("computer_black", "電腦控制黑方（尚未開放）")], widget=ModeRadio, initial="both", required=False)

    def clean_mode(self):
        if self.cleaned_data["mode"] == "computer_black":
            raise forms.ValidationError("電腦控制黑方尚未開放。")
        return "both"

    class Meta:
        model = Game
        fields = ("name", "mode", "player_color")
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
