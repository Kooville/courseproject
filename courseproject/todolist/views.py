from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
from django.utils import timezone
from functools import wraps

from .models import Task, MyUser
from .forms import TaskForm

def my_login_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        user_id = request.session.get("myuser_id")

        if not user_id:
            return redirect("login")

        try:
            request.myuser = MyUser.objects.get(id=user_id)

        except MyUser.DoesNotExist:
            request.session.flush()
            return redirect("login")

        return view_func(request, *args, **kwargs)

    return wrapper

def index(request):

    if request.session.get("myuser_id"):
        return redirect("home")

    return redirect("login")

@my_login_required
def home(request):

    tasks = Task.objects.filter(user=request.myuser).order_by("due_date")

    return render(request, "home.html", {
        "tasks": tasks
    })


@my_login_required
def add_task(request):

    if request.method == "POST":
        form = TaskForm(request.POST)

        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.myuser
            task.save()

            return redirect("home")

    else:
        form = TaskForm()

    return render(request, "task_form.html", {
        "form": form
    })


@my_login_required
def delete_task(request, task_id):

    # Broken access control
    # VULNERABLE VERSION:
    task = get_object_or_404(Task, id=task_id)

    # FIX:
    # task = get_object_or_404(
    #     Task,
    #     id=task_id,
    #     user=request.myuser
    # )

    if request.method == "POST":
        task.delete()

    return redirect("home")


# CSRF
# VULNERABLE VERSION: @csrf_exempt disables CSRF validation.
@csrf_exempt
# FIX: Remove @csrf_exempt
@my_login_required
def complete_task(request, task_id):

    task = get_object_or_404(
        Task,
        id=task_id,
        user=request.myuser
    )

    if request.method == "POST":
        task.completed = not task.completed
        task.save()

    return redirect("home")


@my_login_required
def search_tasks(request):

    query = request.GET.get("q", "").strip()
    tasks = Task.objects.none()

    if query:
        # Injection
        # VULNERABLE VERSION:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM todolist_task "
                "WHERE title LIKE '%" + query + "%' "
                "OR description LIKE '%" + query + "%'"
            )
            task_ids = [row[0] for row in cursor.fetchall()]

        # FIX:
        # with connection.cursor() as cursor:
        #     cursor.execute(
        #         "SELECT id FROM todolist_task "
        #         "WHERE title LIKE %s OR description LIKE %s",
        #         [f"%{query}%", f"%{query}%"]
        #     )
        #     task_ids = [row[0] for row in cursor.fetchall()]

        tasks = Task.objects.filter(
            id__in=task_ids
        ).order_by("due_date")

    return render(request, "search.html", {
        "query": query,
        "tasks": tasks
    })


def register(request):

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        if not username or not password:
            messages.error(request, "All fields are required.")

        elif MyUser.objects.filter(username=username).exists():
            messages.error(request, "Username already exists.")

        else:

            # Cryptographic failures
            # VULNERABLE VERSION:
            user = MyUser(
                username=username,
                password=password
            )

            # FIX:
            # user = MyUser(
            #     username=username,
            #     password=make_password(password)
            # )

            user.save()

            request.session.cycle_key()
            request.session["myuser_id"] = user.id
            request.session["myusername"] = user.username

            return redirect("home")

    return render(request, "register.html")


def login_view(request):

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        # Identification and authentication failures
        # VULNERABLE VERSION:
        # The uncommented version allows unlimited login attempts.

        # FIX:
        # failed_attempts = request.session.get("failed_login_attempts", 0)
        # blocked_until = request.session.get("login_blocked_until")
        # if blocked_until:
        #     blocked_until = timezone.datetime.fromisoformat(blocked_until)
        #     if timezone.now() < blocked_until:
        #         messages.error(request, "Too many failed attempts. Try again later.")
        #         return render(request, "login.html")
        #     request.session["failed_login_attempts"] = 0
        #     request.session.pop("login_blocked_until", None)

        try:
            user = MyUser.objects.get(username=username)
        except MyUser.DoesNotExist:
            # FIX:
            # request.session["failed_login_attempts"] = failed_attempts + 1
            # if request.session["failed_login_attempts"] >= 5:
            #     request.session["login_blocked_until"] = (
            #         timezone.now() + timezone.timedelta(minutes=5)
            #     ).isoformat()
            messages.error(request, "Invalid username or password.")
            return render(request, "login.html")

        # Cryptographic failures
        # VULNERABLE VERSION:
        if user.password == password:

            request.session.cycle_key()
            request.session["myuser_id"] = user.id
            request.session["myusername"] = user.username
            request.session["failed_login_attempts"] = 0
            request.session.pop("login_blocked_until", None)

            return redirect("home")

        # FIX:
        # if check_password(password, user.password):
        #
        #     request.session.cycle_key()
        #     request.session["myuser_id"] = user.id
        #     request.session["myusername"] = user.username
        #
        #     return redirect("home")

        # FIX:
        # request.session["failed_login_attempts"] = failed_attempts + 1
        # if request.session["failed_login_attempts"] >= 5:
        #     request.session["login_blocked_until"] = (
        #         timezone.now() + timezone.timedelta(minutes=5)
        #     ).isoformat()

        messages.error(request, "Invalid username or password.")

    return render(request, "login.html")


@require_POST
def logout_view(request):
    request.session.flush()
    return redirect("login")
