FROM apache/airflow:3.0.2

# Copy your pyproject.toml and install dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir loguru pendulum

# Set the user back to airflow (pip install might change ownership)
USER airflow 