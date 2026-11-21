from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm, UserCreationForm

from .models import Rol, Usuario


class LoginForm(AuthenticationForm):
    """El mensaje de error no revela si falló el usuario o la contraseña (HU-01)."""

    error_messages = {
        "invalid_login": "Usuario o contraseña incorrectos, o el usuario está inactivo.",
        "inactive": "Usuario o contraseña incorrectos, o el usuario está inactivo.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Usuario"
        self.fields["password"].label = "Contraseña"
        self.fields["username"].widget.attrs.update({"autofocus": True, "placeholder": "usuario"})
        self.fields["password"].widget.attrs.update({"placeholder": "••••••••"})


class UsuarioCrearForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ["username", "nombre_completo", "email", "rol", "is_active"]
        labels = {"username": "Nombre de usuario", "is_active": "Activo"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].queryset = Rol.objects.all()
        self.fields["email"].required = True


class UsuarioEditarForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nombre_completo", "email", "rol", "is_active"]
        labels = {"is_active": "Activo"}


class RestablecerPasswordForm(SetPasswordForm):
    pass
