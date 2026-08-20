from djoser.serializers import UserCreateSerializer, UserSerializer
from drf_extra_fields.fields import Base64ImageField
from rest_framework import serializers
from rest_framework import serializers as drf_serializers

from users.models import User


class CustomUserCreateSerializer(UserCreateSerializer):
    """Сериализатор для регистрации пользователя."""

    class Meta(UserCreateSerializer.Meta):
        model = User
        fields = (
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'password',
        )
        extra_kwargs = {
            'email': {'required': True},
            'first_name': {'required': True},
            'last_name': {'required': True},
            'password': {'required': True},
        }

    def validate_email(self, value):
        """Проверяет уникальность email."""
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError(
                'Пользователь с таким email уже существует.'
            )
        return value


class CustomUserSerializer(UserSerializer):
    """Сериализатор для отображения пользователя."""

    is_subscribed = serializers.SerializerMethodField(read_only=True)

    class Meta(UserSerializer.Meta):
        model = User
        fields = (  # type: ignore[assignment]
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'is_subscribed',
            'avatar',
        )

    def get_is_subscribed(self, obj):
        """Проверяет, подписан ли текущий пользователь на автора."""
        request = self.context.get('request')
        if request is None or request.user.is_anonymous:
            return False
        return request.user.subscriptions.filter(author=obj).exists()


class UserWithRecipesSerializer(CustomUserSerializer):
    """Пользователь с рецептами для страницы подписок."""

    recipes = serializers.SerializerMethodField(read_only=True)
    recipes_count = serializers.IntegerField(
        source='recipes.count',
        read_only=True
    )

    class Meta(CustomUserSerializer.Meta):
        fields = (  # type: ignore[assignment]
            CustomUserSerializer.Meta.fields
            + ('recipes', 'recipes_count')
        )

    def get_recipes(self, obj):
        """Возвращает рецепты автора с учётом recipes_limit."""
        from recipes.serializers import RecipeMinifiedSerializer

        request = self.context.get('request')
        limit = None
        if request:
            limit = request.query_params.get('recipes_limit')
        recipes = obj.recipes.all()
        if limit and limit.isdigit():
            recipes = recipes[:int(limit)]
        return RecipeMinifiedSerializer(
            recipes,
            many=True,
            context=self.context
        ).data


class SetAvatarSerializer(serializers.ModelSerializer):
    """Сериализатор для добавления/удаления аватара."""

    avatar = Base64ImageField()

    class Meta:
        model = User
        fields = ('avatar',)

    def validate(self, attrs):
        if 'avatar' not in attrs:
            raise serializers.ValidationError(
                {'avatar': 'Это поле обязательно.'}
            )
        return attrs


class SubscribeSerializer(serializers.ModelSerializer):
    """Сериализатор для подписки/отписки."""

    class Meta:
        model = User
        fields = ()

    def validate(self, data):
        author = self.context.get('author')
        user = self.context['request'].user
        if user == author:
            raise serializers.ValidationError(
                'Нельзя подписаться на самого себя.'
            )
        return data

    def create(self, validated_data):
        from django.db import IntegrityError

        author = self.context.get('author')
        user = self.context['request'].user
        try:
            subscription = user.subscriptions.create(author=author)
        except IntegrityError:
            raise serializers.ValidationError(
                'Вы уже подписаны на этого пользователя.'
            )
        return subscription


class CustomTokenCreateSerializer(drf_serializers.Serializer):
    """Сериализатор для получения токена по email и паролю."""

    email = drf_serializers.EmailField()
    password = drf_serializers.CharField(
        style={'input_type': 'password'},
        trim_whitespace=False,
    )

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        if email and password:
            try:
                self.user = User.objects.get(email=email)
            except User.DoesNotExist:
                self.user = None
            if self.user is None or not self.user.check_password(password):
                msg = 'Невозможно войти с предоставленными учетными данными.'
                raise drf_serializers.ValidationError(
                    msg,
                    code='authorization',
                )
        else:
            msg = 'Необходимо указать "email" и "password".'
            raise drf_serializers.ValidationError(
                msg,
                code='authorization',
            )
        return attrs
