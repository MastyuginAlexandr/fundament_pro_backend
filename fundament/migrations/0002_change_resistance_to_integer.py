from django.db import migrations, models
import re


def extract_resistance_value(resistance_str):
    if isinstance(resistance_str, int):
        return resistance_str
    match = re.search(r'(\d+(?:\.\d+)?)', str(resistance_str))
    if match:
        return int(float(match.group(1)))
    return 150


def convert_resistance_to_integer(apps, schema_editor):
    Soil = apps.get_model('fundament', 'Soil')
    for soil in Soil.objects.all():
        soil.resistance = extract_resistance_value(soil.resistance)
        soil.save()


def reverse_convert_resistance(apps, schema_editor):
    Soil = apps.get_model('fundament', 'Soil')
    for soil in Soil.objects.all():
        soil.resistance = f'R = {soil.resistance} кПа'
        soil.save()


class Migration(migrations.Migration):

    dependencies = [
        ('fundament', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(convert_resistance_to_integer, reverse_convert_resistance),
        migrations.AlterField(
            model_name='soil',
            name='resistance',
            field=models.IntegerField(verbose_name='Расчётное сопротивление (кПа)'),
        ),
    ]

