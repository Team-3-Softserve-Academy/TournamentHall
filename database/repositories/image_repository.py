from dotenv import load_dotenv
import minio
from minio.error import S3Error
import io
import os
import logging

logger = logging.getLogger(__name__)

class ImageRepository:

    def __init__(self):

        load_dotenv("garage/.env.garage")

        access_key=os.getenv("GARAGE_DEFAULT_ACCESS_KEY")
        secret_key=os.getenv("GARAGE_DEFAULT_SECRET_KEY")
        endpoint=os.getenv("GARAGE_DEFAULT_ENDPOINT_URL")
        region=os.getenv("GARAGE_DEFAULT_REGION", "garage")
        self.bucket_name=os.getenv("GARAGE_DEFAULT_BUCKET")

        self.client = minio.Minio(
            endpoint,
            access_key,
            secret_key,
            region=region,
            secure=False,
        )

    def getImageByURL(self, object_key):

        byte_image=None
        image_type=None

        try:
            response=self.client.get_object(self.bucket_name, object_key)
            byte_image=response.read()
            image_type=response.headers["content-type"].split("/")[1]

            logger.info(f"Object retrieved successfully: bucket={self.bucket_name}, object={object_key}")
            return byte_image, image_type
        except S3Error as e:
            logger.exception(f"Exception retrieving object with key={object_key} from bucket={self.bucket_name}: code={e.code}, message={e.message}")
            return None, f"Photo with the key={object_key} is not found"

    def putImageByURL(self, byte_image, image_type, object_key):

        try:
            response = self.client.put_object(
                self.bucket_name,
                object_key,
                io.BytesIO(byte_image),
                len(byte_image),
                f"image/{image_type}"
            )
            logger.info(f"Object uploaded successfully: bucket={self.bucket_name}, object={object_key}")
            return response.object_name, None
        except S3Error as e:
            logger.exception(
                f"Exception uploading object with key={e.object_name} to bucket={e.bucket_name}: code={e.code}, message={e.message}"
            )
            return None, f"Error uploading photo with key='{object_key}' to bucket"
