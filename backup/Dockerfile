# pg_dump must not be older than the database.
FROM postgres:19-alpine
RUN apk add --no-cache age rclone

# The bucket is the rclone remote "backups". The other settings come from the
# environment: RCLONE_CONFIG_BACKUPS_ENDPOINT, _REGION, _ACCESS_KEY_ID and
# _SECRET_ACCESS_KEY.
ENV RCLONE_CONFIG="" \
    RCLONE_CONFIG_BACKUPS_TYPE=s3 \
    RCLONE_CONFIG_BACKUPS_PROVIDER=Other \
    RCLONE_CONFIG_BACKUPS_NO_CHECK_BUCKET=true \
    RCLONE_CONFIG_BACKUPS_FORCE_PATH_STYLE=false

COPY backup.sh restore.sh summary.sh /usr/local/bin/
USER postgres
ENTRYPOINT []
CMD ["backup.sh"]
