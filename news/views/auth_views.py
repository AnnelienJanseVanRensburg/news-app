from django.shortcuts import render, redirect
from django.contrib.auth import (
    login as auth_login,
    logout as auth_logout,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from news.models import Category


def _footer_context():
    return {"footer_categories": Category.objects.all()}


def register(request):
    """
    GET  /register/  — render blank registration form
    POST /register/  — create account and log the user in

    On success the user is logged in immediately and
    redirected to the homepage.

    We import RegisterForm here rather than at the top of
    the file to avoid a circular import — the form imports
    from models which import from views in some Django
    setups.
    """
    from news.forms import RegisterForm

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(
                request,
                f"Welcome, {user.get_full_name() or user.username}! "
                "Your account has been created.",
            )
            return redirect("home")
    else:
        form = RegisterForm()

    context = {
        "form": form,
        **_footer_context(),
    }
    return render(request, "news/register.html", context)


def login(request):
    """
    GET  /login/   — render login form
    POST /login/   — authenticate and log in

    After a successful login the user is redirected to the
    value of the ?next= query param if present, otherwise
    to the homepage. This is the standard Django pattern
    that works automatically with @login_required.

    AuthenticationForm is Django's built-in login form. It
    handles username/password validation and is passed to the
    template so the fields render correctly.
    """
    if request.user.is_authenticated:
        return redirect("home")

    next_url = request.GET.get("next", "")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        next_url = request.POST.get("next", "")
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(
                request,
                f"Welcome back, {user.get_full_name() or user.username}!",
            )
            return redirect(next_url or "home")
        else:
            messages.error(
                request,
                "Invalid username or password. Please try again.",
            )
    else:
        form = AuthenticationForm(request)

    context = {
        "form": form,
        "next": next_url,
        **_footer_context(),
    }
    return render(request, "news/login.html", context)


@login_required
def logout(request):
    """
    POST /logout/

    Logs the user out and redirects to the homepage.
    Only accepts POST to protect against logout CSRF — a
    malicious page could embed an <img> pointing to a GET
    logout URL and silently log the user out.
    """
    if request.method == "POST":
        auth_logout(request)
        messages.success(request, "You have been signed out.")
    return redirect("home")
