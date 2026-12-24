FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir .

# matplotlib needs a writable folder for its cache, also without a home directory.
ENV MPLCONFIGDIR=/tmp/matplotlib

# Do not run as root. The logs are mounted into /data.
RUN useradd --create-home app
USER app
WORKDIR /data

ENTRYPOINT ["can-log-decoder"]
CMD ["--help"]
