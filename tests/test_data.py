from io import BytesIO
from unittest.mock import Mock
from src import data

def test_read_training_data_preserve_list_id(monkeypatch):
    settings = {
        "KEY_ID": "test-key",
        "ACCESS_KEY": "test-secret",
        "S3_ENDPOINT_URL": "http://s3.example.invalid",
        "S3_REGION": "us-east-1",
        "S3_BUCKET": "test-bucket",
        "S3_KEY": "train.csv",
    }
    for name, value in settings.items():
        monkeypatch.setenv(name, value)

    s3 = Mock()
    s3.get_object.return_value = {
        "Body": BytesIO(b"listing_id,price\n001,100\n002,200\n")
    }
    monkeypatch.setattr(data.boto3, "client", Mock(return_value=s3))

    result = data.read_training_data()

    s3.get_object.assert_called_once_with(Bucket="test-bucket", Key="train.csv")
    assert result["listing_id"].tolist() == ["001", "002"]
    assert result["price"].tolist() == [100, 200]