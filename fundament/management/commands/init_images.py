from django.core.management.base import BaseCommand
from django.conf import settings
from minio import Minio
from minio.error import S3Error
from pathlib import Path
import json
import os
import time


class Command(BaseCommand):
    help = 'Загружает изображения из static/images в MinIO если их там нет'

    def handle(self, *args, **options):
        max_retries = 5
        retry_delay = 2
        client = None
        
        for attempt in range(max_retries):
            try:
                client = Minio(
                    settings.MINIO_ENDPOINT,
                    access_key=settings.MINIO_ACCESS_KEY,
                    secret_key=settings.MINIO_SECRET_KEY,
                    secure=settings.MINIO_USE_HTTPS
                )
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    continue
                else:
                    self.stdout.write(
                        self.style.WARNING(f'Не удалось подключиться к MinIO: {e}. Пропускаем инициализацию.')
                    )
                    return

        if not client:
            return

        try:
            bucket_name = settings.MINIO_BUCKET_NAME
            try:
                if not client.bucket_exists(bucket_name):
                    client.make_bucket(bucket_name)
            except S3Error as e:
                self.stdout.write(
                    self.style.WARNING(f'Ошибка при создании bucket: {e}')
                )
                return

            try:
                public_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"AWS": "*"},
                            "Action": ["s3:GetObject"],
                            "Resource": [f"arn:aws:s3:::{bucket_name}/*"]
                        }
                    ]
                }
                client.set_bucket_policy(bucket_name, json.dumps(public_policy))
            except S3Error:
                pass

            base_dir = Path(settings.BASE_DIR)
            images_dir = base_dir / 'fundament' / 'static' / 'images'

            if not images_dir.exists():
                return

            image_files = [
                'soft_clay.png',
                'hard_clay.png',
                'hard_loam.png',
                'medium_sand.png',
                'dense_sand.png',
            ]

            uploaded_count = 0
            skipped_count = 0

            for image_file in image_files:
                image_path = images_dir / image_file
                if not image_path.exists():
                    continue

                try:
                    client.stat_object(bucket_name, image_file)
                    skipped_count += 1
                    continue
                except S3Error:
                    pass

                try:
                    client.fput_object(
                        bucket_name,
                        image_file,
                        str(image_path),
                        content_type='image/png'
                    )
                    uploaded_count += 1
                except S3Error:
                    pass

            if uploaded_count > 0 or skipped_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(f'MinIO: загружено {uploaded_count}, пропущено {skipped_count}')
                )

        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f'Ошибка при инициализации MinIO: {e}. Продолжаем запуск.')
            )
