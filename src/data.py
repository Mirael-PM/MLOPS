import os
from contextlib import closing

import boto3
import pandas as pd


def read_training_data() -> pd.DataFrame:
    settings = (
        'KEY_ID', 'ACCESS_KEY', 'S3_BUCKET', 'S3_KEY', 'S3_ENDPOINT_URL', 'S3_REGION',
    )
    missing = [name for name in settings if not os.getenv(name)]
    if missing:
        raise RuntimeError(f'Заполните настройки S3: {", ".join(missing)}')

    s3 = boto3.client(
        's3',
        endpoint_url=os.environ['S3_ENDPOINT_URL'],
        aws_access_key_id=os.environ['KEY_ID'],
        aws_secret_access_key=os.environ['ACCESS_KEY'],
        region_name=os.environ['S3_REGION'],
    )
    response = s3.get_object(Bucket=os.environ['S3_BUCKET'], Key=os.environ['S3_KEY'])
    with closing(response['Body']) as body:
        return pd.read_csv(body, dtype={'listing_id': 'string'})
