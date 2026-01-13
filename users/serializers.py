from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User, Contact, ConfirmEmailToken


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор для модели User"""

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name',
            'company', 'position', 'type', 'phone',
            'date_of_birth', 'is_active', 'date_joined'
        ]
        read_only_fields = ['id', 'is_active', 'date_joined']


class RegisterSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации пользователя"""

    email = serializers.EmailField(
        required=True,
        validators=[UniqueValidator(queryset=User.objects.all())]
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = [
            'email', 'password', 'password2',
            'first_name', 'last_name', 'company', 'position',
            'type', 'phone', 'date_of_birth'
        ]
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': False},
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Пароли не совпадают"}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')

        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            company=validated_data.get('company', ''),
            position=validated_data.get('position', ''),
            type=validated_data.get('type', 'buyer'),
            phone=validated_data.get('phone', ''),
            date_of_birth=validated_data.get('date_of_birth', ''),
            is_active=False
        )

        ConfirmEmailToken.objects.create(user=user)

        return user


class LoginSerializer(serializers.Serializer):
    """Сериализатор для входа пользователя"""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(request=self.context.get('request'),
                                email=email, password=password)

            if not user:
                raise serializers.ValidationError(
                    'Неверный email или пароль'
                )

            if not user.is_active:
                raise serializers.ValidationError(
                    'Аккаунт не активирован. Проверьте email'
                )

        else:
            raise serializers.ValidationError(
                'Необходимо указать email и пароль'
            )

        attrs['user'] = user
        return attrs


class ContactSerializer(serializers.ModelSerializer):
    """Сериализатор для контактов пользователя"""

    user = serializers.HiddenField(default=serializers.CurrentUserDefault())

    class Meta:
        model = Contact
        fields = [
            'id', 'user', 'contact_type', 'city', 'street',
            'house', 'structure', 'building', 'apartment',
            'description', 'phone'
        ]
        read_only_fields = ['id', 'user']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)

    def validate(self, attrs):
        phone = attrs.get('phone', '')
        if not phone:
            raise serializers.ValidationError({
                'phone': 'Телефон обязателен для заполнения'
            })

        required_fields = ['city', 'street', 'house']
        for field in required_fields:
            if not attrs.get(field):
                raise serializers.ValidationError({
                    field: f'Поле {field} обязательно'
                })

        return attrs


class ConfirmEmailSerializer(serializers.Serializer):
    """Сериализатор для подтверждения email"""

    token = serializers.CharField(required=True)

    def validate(self, attrs):
        token = attrs.get('token')

        try:
            confirm_token = ConfirmEmailToken.objects.get(key=token)
            attrs['confirm_token'] = confirm_token
        except ConfirmEmailToken.DoesNotExist:
            raise serializers.ValidationError('Неверный токен')

        return attrs


class PasswordResetSerializer(serializers.Serializer):
    """Сериализатор для сброса пароля"""

    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        if not User.objects.filter(email=value).exists():
            raise serializers.ValidationError('Пользователь с таким email не найден')
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Сериализатор для подтверждения сброса пароля"""

    token = serializers.CharField(required=True)
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password]
    )
    password2 = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {"password": "Пароли не совпадают"}
            )

        token = attrs.get('token')
        try:
            confirm_token = ConfirmEmailToken.objects.get(key=token)
            attrs['confirm_token'] = confirm_token
        except ConfirmEmailToken.DoesNotExist:
            raise serializers.ValidationError('Неверный токен')

        return attrs
