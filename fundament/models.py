from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from decimal import Decimal


class SoilManager(models.Manager):
    def active(self):
        return self.filter(is_deleted=False)


class Soil(models.Model):
    name = models.CharField(max_length=200, verbose_name='Наименование')
    description = models.TextField(verbose_name='Описание', blank=True)
    resistance = models.IntegerField(verbose_name='Расчётное сопротивление (кПа)')
    category = models.CharField(max_length=100, verbose_name='Категория плотности', blank=True)
    image_key = models.CharField(max_length=255, null=True, blank=True, verbose_name='Ключ изображения')
    is_deleted = models.BooleanField(default=False, verbose_name='Удалён')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')

    objects = SoilManager()

    class Meta:
        verbose_name = 'Тип грунта'
        verbose_name_plural = 'Типы грунтов'
        db_table = 'fundament_soil'

    def __str__(self):
        return self.name


class FoundationManager(models.Manager):
    def get_draft_for_user(self, user):
        return self.filter(creator=user, status='черновик').first()

    def active(self):
        return self.exclude(status='удалён')


class Foundation(models.Model):
    STATUS_CHOICES = [
        ('черновик', 'Черновик'),
        ('удалён', 'Удалён'),
        ('сформирован', 'Сформирован'),
        ('завершён', 'Завершён'),
        ('отклонён', 'Отклонён'),
    ]

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='черновик', verbose_name='Статус')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    creator = models.ForeignKey(User, on_delete=models.RESTRICT, related_name='created_foundations', verbose_name='Создатель')
    formed_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата формирования')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата завершения')
    moderator = models.ForeignKey(User, on_delete=models.RESTRICT, related_name='moderated_foundations', null=True, blank=True, verbose_name='Модератор')
    required_load = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='Требуемая нагрузка (кН)')
    total_depth = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='Суммарная глубина')
    piles_count = models.IntegerField(null=True, blank=True, verbose_name='Количество свай')

    objects = FoundationManager()

    class Meta:
        verbose_name = 'Фундамент'
        verbose_name_plural = 'Фундаменты'
        db_table = 'fundament_foundation'
        constraints = [
            models.UniqueConstraint(
                fields=['creator', 'status'],
                condition=Q(status='черновик'),
                name='unique_draft_per_user'
            )
        ]

    def __str__(self):
        return f'Фундамент #{self.id} - {self.status}'

    def clean(self):
        if self.status == 'черновик':
            existing = Foundation.objects.filter(
                creator=self.creator,
                status='черновик'
            ).exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError('У пользователя уже есть заявка в статусе черновик')

    def calculate_result(self):
        foundation_soils = self.foundation_soils.select_related('soil').all()
        
        if not foundation_soils.exists():
            self.total_depth = None
            self.piles_count = None
            return
        
        total_depth = sum(float(fs.depth) for fs in foundation_soils)
        self.total_depth = Decimal(str(total_depth))
        
        if not self.required_load:
            self.piles_count = None
            return
        
        total_resistance_weighted = Decimal('0')
        total_depth_decimal = Decimal('0')
        
        for fs in foundation_soils:
            resistance_value = Decimal(str(fs.soil.resistance))
            depth_decimal = Decimal(str(fs.depth))
            total_resistance_weighted += resistance_value * depth_decimal
            total_depth_decimal += depth_decimal
        
        if total_depth_decimal > 0:
            avg_resistance = total_resistance_weighted / total_depth_decimal
            if avg_resistance > 0:
                piles_count = int(self.required_load / avg_resistance)
                self.piles_count = piles_count
            else:
                self.piles_count = None
        else:
            self.piles_count = None

    def save(self, *args, **kwargs):
        if self.status == 'завершён' and not self.completed_at:
            from django.utils import timezone
            self.completed_at = timezone.now()
            self.calculate_result()
        super().save(*args, **kwargs)


class FoundationSoil(models.Model):
    foundation = models.ForeignKey(Foundation, on_delete=models.RESTRICT, related_name='foundation_soils', verbose_name='Фундамент')
    soil = models.ForeignKey(Soil, on_delete=models.RESTRICT, related_name='foundation_soils', verbose_name='Тип грунта')
    depth = models.DecimalField(max_digits=8, decimal_places=2, verbose_name='Глубина вхождения сваи')

    class Meta:
        verbose_name = 'Грунт в фундаменте'
        verbose_name_plural = 'Грунты в фундаментах'
        db_table = 'fundament_foundationsoil'
        unique_together = [['foundation', 'soil']]

    def __str__(self):
        return f'{self.foundation} - {self.soil}'


@receiver(post_save, sender=FoundationSoil)
def update_foundation_on_save(sender, instance, **kwargs):
    instance.foundation.calculate_result()
    instance.foundation.save(update_fields=['total_depth', 'piles_count'])


@receiver(post_delete, sender=FoundationSoil)
def update_foundation_on_delete(sender, instance, **kwargs):
    instance.foundation.calculate_result()
    instance.foundation.save(update_fields=['total_depth', 'piles_count'])
