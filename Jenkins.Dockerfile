FROM jenkins/jenkins:lts-jdk21

USER root

# The pipeline runs Python tests, Docker commands, AWS CLI commands, and health checks.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        awscli \
        curl \
        docker.io \
        git \
        python3 \
        python3-venv \
    && rm -rf /var/lib/apt/lists/*

# The pipeline sends build mail through Jenkins' Email Extension plugin.
RUN jenkins-plugin-cli --plugins "email-ext"

USER jenkins
