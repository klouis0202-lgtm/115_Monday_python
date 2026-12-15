from io import BytesIO

from django import forms
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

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


class AvatarUploadForm(forms.Form):
    avatar = forms.FileField(
        label="大頭貼",
        widget=forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
        help_text="支援 JPEG、PNG、WebP 靜態圖片，檔案上限 5 MiB。",
    )

    def clean_avatar(self):
        uploaded = self.cleaned_data["avatar"]
        if uploaded.size > 5 * 1024 * 1024:
            raise forms.ValidationError("大頭貼檔案不可超過 5 MiB。")

        try:
            with Image.open(uploaded, formats=("JPEG", "PNG", "WEBP")) as image:
                if image.width * image.height > 16_000_000:
                    raise forms.ValidationError("圖片不可超過 1,600 萬像素。")
                if getattr(image, "is_animated", False):
                    raise forms.ValidationError("請選擇靜態圖片。")
                oriented = ImageOps.exif_transpose(image).convert("RGBA")
                edge = min(*oriented.size, 256)
                avatar = ImageOps.fit(oriented, (edge, edge), Image.Resampling.LANCZOS)
                avatar.info.clear()
                output = BytesIO()
                avatar.save(output, format="WEBP", quality=85)
        except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError) as exc:
            raise forms.ValidationError("無法讀取圖片，請選擇有效的 JPEG、PNG 或 WebP。") from exc

        return ContentFile(output.getvalue())
