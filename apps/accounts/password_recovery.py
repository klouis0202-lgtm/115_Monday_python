import time

from allauth.account.adapter import get_adapter
from allauth.account.forms import ResetPasswordForm
from allauth.account.internal.flows.password_reset_by_code import PasswordResetVerificationProcess
from allauth.account.models import EmailAddress
from allauth.account.views import CompletePasswordResetView, ConfirmPasswordResetCodeView
from django.contrib.auth.decorators import login_not_required
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.crypto import constant_time_compare
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache

from .email_backend import ResendDeliveryError


def get_recovery_address(email, *, lock=False):
    query = EmailAddress.objects.filter(email__iexact=email, verified=True).select_related("user")
    if lock:
        query = query.select_for_update()
    addresses = list(query[:2])
    if len(addresses) == 1:
        user = addresses[0].user
        if user.is_active and user.has_usable_password():
            return addresses[0]
    return None


class RecoveryProcess(PasswordResetVerificationProcess):
    def bound_user(self, *, lock=False):
        if not self.user:
            return None
        address = get_recovery_address(self.state["email"], lock=lock)
        user = address.user if address else None
        if (
            user is not None
            and user.pk == self.user.pk
            and self.is_valid()
            and constant_time_compare(self.state.get("password_binding", ""), user.get_session_auth_hash())
        ):
            return user
        return None

    def send_replacement_code(self, recipient, previous_code):
        adapter = get_adapter()
        for _ in range(3):
            code = adapter.generate_password_reset_code()
            if code != previous_code:
                self.state["code"] = code
                adapter.send_mail(
                    "account/email/password_reset_code", recipient,
                    {"request": self.request, "code": code},
                )
                return
        raise ResendDeliveryError("Could not generate a replacement reset code")

    def confirm_code(self):
        # Confirm recovery independently of account email verification.
        self.state["code_confirmed"] = True
        self.state["at"] = time.time()
        self.persist()


class PasswordRecoveryForm(ResetPasswordForm):
    def clean_email(self):
        return get_adapter().clean_email(self.cleaned_data["email"].lower())

    def save(self, request, **kwargs):
        email = self.cleaned_data["email"]
        address = get_recovery_address(email)
        user = address.user if address else None
        previous = RecoveryProcess.resume(request)
        if previous is not None and (
            previous.state["email"] != email or previous.state.get("code_confirmed")
        ):
            previous = None
        process = RecoveryProcess(request, RecoveryProcess.initial_state(user, email), user)
        if address is not None:
            process.state["password_binding"] = user.get_session_auth_hash()
            try:
                process.send_replacement_code(address.email, previous.code if previous is not None else None)
            except ResendDeliveryError:
                if previous is not None and previous.is_valid():
                    return email
                process = RecoveryProcess(request, RecoveryProcess.initial_state(None, email))
        process.persist()
        return email


class PasswordRecoveryCodeView(ConfirmPasswordResetCodeView):
    @method_decorator(login_not_required)
    @method_decorator(never_cache)
    def dispatch(self, request, *args, **kwargs):
        if RecoveryProcess.resume(request) is None:
            return self.restart_recovery()
        return super().dispatch(request, *args, **kwargs)

    def form_invalid(self, form):
        response = super().form_invalid(form)
        if response.status_code == 302:
            return self.restart_recovery()
        return response

    @transaction.atomic
    def form_valid(self, form):
        process = RecoveryProcess(self.request, self._process.state)
        if process.bound_user(lock=True) is None:
            process.abort()
            return self.restart_recovery()
        self._process = process
        return super().form_valid(form)

    def restart_recovery(self):
        return redirect(self.passthrough_next_url(reverse("account_reset_password")))


class PasswordRecoveryCompleteView(CompletePasswordResetView):
    @transaction.atomic
    def form_valid(self, form):
        process = RecoveryProcess(self.request, self._process.state)
        user = process.bound_user(lock=True)
        if user is None:
            process.abort()
            return redirect(self.passthrough_next_url(reverse("account_reset_password")))
        form.user = user
        self._process = RecoveryProcess(self.request, process.state, user)
        return super().form_valid(form)
