import json
import time

import boto3
from botocore.exceptions import ClientError
from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Ensure MinIO/S3 bucket exists with public read policy for media assets."

    def handle(self, *args, **options):
        if not settings.USE_S3_STORAGE:
            self.stdout.write("USE_S3_STORAGE is false — skipping bucket init.")
            return

        s3 = boto3.client(
            "s3",
            endpoint_url=settings.AWS_S3_ENDPOINT_URL,
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME,
        )
        bucket = settings.AWS_STORAGE_BUCKET_NAME

        for attempt in range(1, 16):
            try:
                try:
                    s3.head_bucket(Bucket=bucket)
                    self.stdout.write(f"Bucket '{bucket}' already exists.")
                except ClientError:
                    s3.create_bucket(Bucket=bucket)
                    self.stdout.write(self.style.SUCCESS(f"Created bucket '{bucket}'."))

                public_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Principal": {"AWS": ["*"]},
                            "Action": ["s3:GetObject"],
                            "Resource": [f"arn:aws:s3:::{bucket}/*"],
                        }
                    ],
                }
                s3.put_bucket_policy(Bucket=bucket, Policy=json.dumps(public_policy))
                self.stdout.write(self.style.SUCCESS(f"Public-read policy applied to '{bucket}'."))
                return
            except Exception as exc:
                self.stdout.write(f"Waiting for MinIO/S3 ({attempt}/15): {exc}")
                time.sleep(2)

        self.stderr.write(self.style.WARNING("Could not initialize MinIO/S3 bucket in time."))
