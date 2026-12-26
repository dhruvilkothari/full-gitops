pipeline {
    agent any

    options {
        disableConcurrentBuilds()
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE_REPO = 'kotharidhruvil/fastapi-task-api'
    }

    stages {
        stage('Version') {
            steps {
                script {
                    env.IMAGE_TAG = "1.0.${env.BUILD_NUMBER}-${env.GIT_COMMIT.take(7)}"
                }
                echo "Building ${env.IMAGE_REPO}:${env.IMAGE_TAG}"
            }
        }

        stage('Test') {
            steps {
                dir('Fastapi') {
                    sh '''
                        python3 -m venv ../.ci-venv
                        ../.ci-venv/bin/python -m pip install -r requirements.txt
                        ../.ci-venv/bin/python -m pytest -v
                    '''
                }
            }
        }

        stage('Build image') {
            steps {
                dir('Fastapi') {
                    sh 'docker build -t "$IMAGE_REPO:$IMAGE_TAG" .'
                }
            }
        }

        stage('Push image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_TOKEN'
                )]) {
                    sh '''
                        set +x
                        export DOCKER_CONFIG="$(mktemp -d)"
                        trap 'rm -rf "$DOCKER_CONFIG"' EXIT
                        printf '%s' "$DOCKER_TOKEN" | docker login -u "$DOCKER_USER" --password-stdin
                        for attempt in 1 2 3; do
                            if docker push "$IMAGE_REPO:$IMAGE_TAG"; then
                                exit 0
                            fi
                            if [ "$attempt" -lt 3 ]; then
                                echo "Push failed; retrying in $((attempt * 10)) seconds"
                                sleep "$((attempt * 10))"
                            fi
                        done
                        exit 1
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Published ${env.IMAGE_REPO}:${env.IMAGE_TAG}"
        }
    }
}
