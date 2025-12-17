import os
from minio import Minio
from minio.error import S3Error
from io import BytesIO

class S3Storage:
    def init_app(self, app):
        self.bucket = app.config['S3_BUCKET']
        self.client = Minio(
            app.config['S3_ENDPOINT'],
            access_key=app.config['S3_ACCESS_KEY'],
            secret_key=app.config['S3_SECRET_KEY'],
            secure=False
        )
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                # Create default banner
                default_banner = b'<div class="text-blue-600">System operating normally.</div>'
                self.client.put_object(self.bucket, 'system/banner.html', BytesIO(default_banner), len(default_banner))
        except:
            pass

    def upload_file(self, file_obj, object_name, content_type='application/octet-stream'):
        try:
            # Handle FileStorage or bytes
            if hasattr(file_obj, 'read'):
                file_obj.seek(0, os.SEEK_END)
                size = file_obj.tell()
                file_obj.seek(0)
                data = file_obj
            else:
                data = BytesIO(file_obj)
                size = len(file_obj)

            self.client.put_object(self.bucket, object_name, data, size, content_type=content_type)
            return {'success': True, 'url': f"/{self.bucket}/{object_name}", 'size': size}
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def download_file(self, object_name):
        try:
            response = self.client.get_object(self.bucket, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            return {'success': True, 'data': data, 'content_type': response.headers.get('content-type')}
        except Exception as e:
            return {'success': False, 'error': str(e)}

storage = S3Storage()