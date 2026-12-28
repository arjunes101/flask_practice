pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        timestamps()
    }

    triggers {
        // Keeps port 8080 private while checking GitHub for pushed commits.
        pollSCM('H/2 * * * *')
    }

    environment {
        AWS_REGION = 'ap-south-1'
        AWS_ACCOUNT_ID = '298379897978'
        ECR_REPOSITORY = 'student-registration'
        EC2_TARGET = 'i-073fd1ad2a60005cd (Jenkins and Docker host)'
        FAILED_STAGE = 'Checkout'
    }

    stages {
        stage('Checkout') {
            steps {
                script { env.FAILED_STAGE = 'Checkout' }
                checkout scm
                script {
                    env.IMAGE_TAG = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                    def sourceBranch = env.BRANCH_NAME ?: env.GIT_BRANCH ?: 'main'
                    env.DEPLOY_BRANCH = sourceBranch.replaceFirst(/^refs\/remotes\/origin\//, '').replaceFirst(/^origin\//, '')
                }
            }
        }

        stage('Install') {
            steps {
                script { env.FAILED_STAGE = 'Install' }
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                script { env.FAILED_STAGE = 'Test' }
                sh '''
                    set -eu
                    container_name="student-registration-mongo-${BUILD_NUMBER}"
                    cleanup() { docker rm -f "$container_name" >/dev/null 2>&1 || true; }
                    trap cleanup EXIT

                    docker run -d --name "$container_name" -p 27017:27017 mongo:7.0
                    ready=0
                    for attempt in $(seq 1 30); do
                        if docker exec "$container_name" mongosh --quiet --eval 'db.adminCommand("ping").ok' 2>/dev/null | grep -q 1; then
                            ready=1
                            break
                        fi
                        sleep 2
                    done
                    if [ "$ready" -ne 1 ]; then
                        echo 'MongoDB test service did not become ready.' >&2
                        exit 1
                    fi

                    MONGO_URI='mongodb://127.0.0.1:27017/test_student_db' \
                    SECRET_KEY='ci-test-only-key' \
                    .venv/bin/pytest -q
                '''
            }
        }

        stage('Build') {
            steps {
                script { env.FAILED_STAGE = 'Build' }
                sh '''
                    set -eu
                    registry="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
                    image_uri="$registry/$ECR_REPOSITORY:$IMAGE_TAG"
                    docker build --tag "$image_uri" .
                '''
            }
        }

        stage('Push to ECR') {
            steps {
                script { env.FAILED_STAGE = 'Push to ECR' }
                sh '''
                    set -eu
                    registry="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
                    image_uri="$registry/$ECR_REPOSITORY:$IMAGE_TAG"
                    aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$registry"
                    docker push "$image_uri"
                '''
            }
        }

        stage('Deploy to EC2') {
            steps {
                script { env.FAILED_STAGE = 'Deploy to EC2' }
                withCredentials([
                    string(credentialsId: 'mongo-uri', variable: 'MONGO_URI'),
                    string(credentialsId: 'flask-secret-key', variable: 'SECRET_KEY')
                ]) {
                    sh '''
                        set -eu
                        registry="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
                        image_uri="$registry/$ECR_REPOSITORY:$IMAGE_TAG"

                        aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$registry"
                        docker pull "$image_uri"
                        docker rm -f student-registration >/dev/null 2>&1 || true
                        docker run -d --name student-registration --restart unless-stopped \
                            --env MONGO_URI --env SECRET_KEY \
                            -p 5000:5000 "$image_uri"
                    '''
                }
            }
        }

        stage('Verify deployment') {
            steps {
                script { env.FAILED_STAGE = 'Deploy verification' }
                sh '''
                    set -eu
                    for attempt in $(seq 1 12); do
                        if curl --fail --silent http://127.0.0.1:5000/health; then
                            exit 0
                        fi
                        sleep 5
                    done
                    echo 'Health check failed' >&2
                    docker logs --tail 100 student-registration || true
                    exit 1
                '''
            }
        }
    }

    post {
        success {
            emailext(
                to: "${env.EMAIL_TO}",
                subject: "[SUCCESS] Student Registration deployment ${env.IMAGE_TAG}",
                body: "Deployment succeeded.\nBranch: ${env.DEPLOY_BRANCH ?: 'main'}\nCommit: ${env.IMAGE_TAG}\nImage: ${env.AWS_ACCOUNT_ID}.dkr.ecr.${env.AWS_REGION}.amazonaws.com/${env.ECR_REPOSITORY}:${env.IMAGE_TAG}\nEC2 target: ${env.EC2_TARGET}\nHealth check: /health passed.\nPipeline run: ${env.BUILD_URL}"
            )
        }
        failure {
            emailext(
                to: "${env.EMAIL_TO}",
                subject: "[FAILURE] Student Registration pipeline ${env.IMAGE_TAG ?: env.BUILD_NUMBER}",
                body: "Pipeline failed during stage: ${env.FAILED_STAGE ?: 'Checkout or pipeline startup'}.\nBranch: ${env.DEPLOY_BRANCH ?: env.BRANCH_NAME ?: 'main'}\nCommit: ${env.IMAGE_TAG ?: env.GIT_COMMIT ?: 'unavailable'}\nImage tag: ${env.IMAGE_TAG ?: 'not built'}\nEC2 target: ${env.EC2_TARGET}\nPipeline logs: ${env.BUILD_URL}console"
            )
        }
    }
}
