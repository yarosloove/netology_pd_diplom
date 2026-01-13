from rest_framework import generics, viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .email_service import send_registration_email, send_password_reset_email
from .forms import RegisterForm, ProfileForm, ContactForm, PasswordChangeForm
from .models import User, Contact, ConfirmEmailToken
from .serializers import (
    UserSerializer, RegisterSerializer, LoginSerializer,
    ContactSerializer, ConfirmEmailSerializer,
    PasswordResetSerializer, PasswordResetConfirmSerializer
)
from django.contrib.auth import get_user_model

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Регистрация нового пользователя"""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        confirm_token = ConfirmEmailToken.objects.filter(user=user).first()

        if confirm_token:
            send_registration_email(user, confirm_token)

        print(f"Токен подтверждения: {confirm_token.key}")

        return Response(
            {
                'message': 'Пользователь зарегистрирован. Проверьте электронную почту.',
                'user_id': user.id,
                'email': user.email,
                'site_name': 'YaroslavShop',
                'note': 'Email выведен в консоль Django (режим разработки)'
            },
            status=status.HTTP_201_CREATED
        )


class LoginView(ObtainAuthToken):
    """Вход пользователя"""

    serializer_class = LoginSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        token, created = Token.objects.get_or_create(user=user)

        print(f"Токен авторизации: {token.key}")
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        })


class ConfirmEmailView(generics.GenericAPIView):
    """Подтверждение email"""

    serializer_class = ConfirmEmailSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_token = serializer.validated_data['confirm_token']
        user = confirm_token.user

        user.is_active = True
        user.save()

        confirm_token.delete()

        token, created = Token.objects.get_or_create(user=user)

        return Response({
            'message': 'Email подтвержден успешно',
            'token': token.key,
            'user': UserSerializer(user).data
        })


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet для пользователей"""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        if self.request.user.is_staff:
            return User.objects.all()
        return User.objects.filter(id=self.request.user.id)

    def get_object(self):

        return self.request.user

    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """Получить/обновить профиль текущего пользователя"""
        if request.method == 'GET':
            serializer = self.get_serializer(request.user)
            return Response(serializer.data)

        serializer = self.get_serializer(
            request.user,
            data=request.data,
            partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def change_password(self, request):
        """Смена пароля"""
        user = request.user
        old_password = request.data.get('Текущий пароль')
        new_password = request.data.get('Новый пароль')

        if not user.check_password(old_password):
            return Response(
                {'error': 'Неверный текущий пароль'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(new_password)
        user.save()

        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)

        return Response({
            'message': 'Пароль успешно изменен',
            'token': token.key
        })


class ContactViewSet(viewsets.ModelViewSet):
    """ViewSet для контактов пользователя"""

    serializer_class = ContactSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Contact.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class PasswordResetView(generics.GenericAPIView):
    """Сброс пароля - запрос"""

    serializer_class = PasswordResetSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        user = User.objects.get(email=email)

        confirm_token = ConfirmEmailToken.objects.create(user=user)
        send_password_reset_email(user, confirm_token)

        print(f"Сброс пароля")
        print(f"User: {user.email} (ID: {user.id})")
        print(f"Токен: {confirm_token.key}")

        return Response({
            'message': 'Письмо с подтверждением отправлено на ваш email'
        })


class PasswordResetConfirmView(generics.GenericAPIView):
    """Сброс пароля - подтверждение"""

    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_token = serializer.validated_data['confirm_token']
        user = confirm_token.user
        new_password = serializer.validated_data['password']

        user.set_password(new_password)
        user.save()

        confirm_token.delete()

        Token.objects.filter(user=user).delete()
        token = Token.objects.create(user=user)

        return Response({
            'message': 'Пароль успешно изменен',
            'token': token.key,
            'user': UserSerializer(user).data
        })


class LogoutView(generics.GenericAPIView):
    """Выход из системы"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()

        return Response({
            'message': 'Вы успешно вышли из системы'
        })


"""ФРОНТ"""


def login_view(request):
    """Вход в акк"""
    if request.user.is_authenticated:
        messages.info(request, 'Вы уже вошли в систему')
        return redirect('home')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        if not email or not password:
            messages.error(request, 'Заполните все поля')
            return render(request, 'users/login.html')

        user = authenticate(request, username=email, password=password)

        if user is not None:
            if user.is_active:
                login(request, user)
                messages.success(request, f'Вход выполнен! Привет, {user.first_name or user.email}!')
                return redirect('home')
            else:
                messages.error(request, 'Аккаунт не активирован')
        else:
            messages.error(request, 'Неверный email или пароль')

    return render(request, 'users/login.html')


def register_view(request):
    """Регистрация"""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active = False
            user.type = form.cleaned_data.get('type', 'buyer')
            user.save()

            token = ConfirmEmailToken.objects.create(user=user)

            """Если письмо не пришло"""
            print(f"Пользователь: {user.email}")
            print(f"Токен: {token.key}")
            print(f"URL для тестирования: http://127.0.0.1:8000/confirm-email/?token={token.key}")

            send_registration_email(user, token)

            request.session['registration_token'] = token.key
            request.session['registration_email'] = user.email
            request.session['user_id'] = user.id
            request.session['user_type'] = user.type

            messages.success(
                request,
                f'Регистрация успешна! Проверьте почту!'
            )
            return redirect('registration-success')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')

    else:
        form = RegisterForm()

    return render(request, 'users/register.html', {'form': form})


@login_required
def profile_view(request):
    """Профиль пользователя"""
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлен!')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)

    contacts = Contact.objects.filter(user=request.user)

    stats = {}
    if request.user.is_shop():
        from products.models import ProductInfo
        from orders.models import OrderItem

        stats['products_count'] = ProductInfo.objects.filter(
            shop__user=request.user
        ).count()

        stats['orders_count'] = OrderItem.objects.filter(
            product_info__shop__user=request.user
        ).count()

        stats['total_revenue'] = sum(
            item.total_price for item in OrderItem.objects.filter(
                product_info__shop__user=request.user
            )
        )

    return render(request, 'users/profile.html', {
        'form': form,
        'contacts': contacts,
        'stats': stats
    })


@login_required
def password_change_view(request):
    """Смена пароля"""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Пароль успешно изменен!')
            return redirect('frontend-profile')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'users/password_change.html', {'form': form})


@login_required
def contact_create_view(request):
    """Создание контакта"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            try:
                contact = form.save(commit=False)
                contact.user = request.user
                contact.save()
                messages.success(request, 'Адрес успешно добавлен!')
                return redirect('profile')
            except Exception as e:
                messages.error(request, f'Ошибка при сохранении: {str(e)}')
        else:
            print("Ошибки формы:", form.errors)
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = ContactForm()

    return render(request, 'users/contact_add.html', {'form': form})


@login_required
def contact_update_view(request, pk):
    """Редактирование контакта"""
    contact = get_object_or_404(Contact, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ContactForm(request.POST, instance=contact)
        if form.is_valid():
            form.save()
            messages.success(request, 'Контакт успешно обновлен!')
            return redirect('profile')
        else:
            messages.error(request, 'Пожалуйста, исправьте ошибки в форме')
    else:
        form = ContactForm(instance=contact)

    return render(request, 'users/contact_form.html', {
        'form': form,
        'contact': contact
    })


@login_required
def contact_delete_view(request, pk):
    """Удаление контакта"""
    contact = get_object_or_404(Contact, pk=pk, user=request.user)

    if request.method == 'POST':
        contact.delete()
        messages.success(request, 'Контакт удален!')
        return redirect('profile')

    return render(request, 'users/contact_confirm_delete.html', {'contact': contact})


def logout_view(request):
    """Выход из системы"""
    logout(request)
    messages.success(request, 'Вы успешно вышли из системы.')
    return redirect('home')


def registration_success_view(request):
    """Страница успешной регистрации"""
    token = request.session.get('registration_token', '')
    email = request.session.get('registration_email', '')

    if 'registration_token' in request.session:
        del request.session['registration_token']
    if 'registration_email' in request.session:
        del request.session['registration_email']

    return render(request, 'users/registration_success.html', {
        'token': token,
        'email': email
    })


def confirm_email_view(request):
    """Страница подтверждения email"""

    token = request.GET.get('token') or request.POST.get('token')

    if request.method == 'POST':
        token = request.POST.get('token')
        print(f" Токен из формы: '{token}'")
        print(f" Длина: {len(token) if token else 0}")

        if token:
            try:
                confirm_token = ConfirmEmailToken.objects.get(key=token)
                print(f" Токен найден в БД!")
                print(f"   ID токена: {confirm_token.id}")
                print(f"   Пользователь: {confirm_token.user.email}")
                print(f"   Статус пользователя до: {confirm_token.user.is_active}")

                user = confirm_token.user
                user.is_active = True
                user.save()

                print(f"   Статус пользователя после: {user.is_active}")

                confirm_token.delete()

                print(f" Токен удален из БД")

                messages.success(request, ' Email успешно подтвержден! Аккаунт активирован.')
                print(f" Сообщение добавлено, редирект на login")

                return redirect('frontend-login')

            except ConfirmEmailToken.DoesNotExist:
                print(f" Токен '{token}' не найден в БД")
                messages.error(request, ' Неверный токен подтверждения')
            except Exception as e:
                print(f" Ошибка: {e}")
                messages.error(request, f'Ошибка: {str(e)}')

    return render(request, 'users/confirm_email.html', {'token': token})


def password_reset_view(request):
    """Форма запроса сброса пароля"""

    if request.method == 'POST':
        email = request.POST.get('email')

        try:
            user = User.objects.get(email=email)

            confirm_token = ConfirmEmailToken.objects.create(user=user)
            send_password_reset_email(user, confirm_token)
            reset_url = request.build_absolute_uri(
                f'/password-reset/confirm/?token={confirm_token.key}'
            )

            """Сброс пароля"""
            print(f"Email: {user.email}\n"
                  f"Токен: {confirm_token.key}\n"
                  )

            messages.success(
                request,
                f'Токен для сброса пароля отправлен на {user.email}.'
            )
            return redirect('password_reset_done')

        except User.DoesNotExist:
            messages.error(request, 'Пользователь с таким email не найден')

    return render(request, 'users/password_reset_form.html')


def password_reset_done_view(request):
    """Страница после отправки запроса"""
    return render(request, 'users/password_reset_done.html')


def password_reset_confirm_view_page(request):
    """Страница для ввода нового пароля фронт"""
    token = request.GET.get('token') or request.POST.get('token')

    if request.method == 'POST':
        if not token:
            messages.error(request, 'Токен не указан')
            return render(request, 'users/password_reset_confirm.html')

        try:
            confirm_token = ConfirmEmailToken.objects.get(key=token)
            user = confirm_token.user

            password1 = request.POST.get('password1')
            password2 = request.POST.get('password2')

            if password1 != password2:
                messages.error(request, 'Пароли не совпадают')
            elif len(password1) < 8:
                messages.error(request, 'Пароль должен быть не менее 8 символов')
            else:
                user.set_password(password1)
                user.save()
                confirm_token.delete()

                messages.success(request, 'Пароль успешно изменен! Теперь вы можете войти с новым паролем.')
                return redirect('frontend-login')

        except ConfirmEmailToken.DoesNotExist:
            messages.error(request, 'Неверный или устаревший токен')

    return render(request, 'users/password_reset_confirm.html', {'token': token})
