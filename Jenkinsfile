pipeline {
    agent any

    parameters {
        booleanParam(
            name: 'ENABLE_DOCKER_VALIDATION',
            defaultValue: true,
            description: 'Attempt Docker image build and Compose validation if Docker Engine is running'
        )
        booleanParam(
            name: 'USE_JENKINS_TELEGRAM_CREDENTIAL',
            defaultValue: false,
            description: 'Inject TELEGRAM_BOT_TOKEN from Jenkins Credentials (id: smart-attendance-telegram-token)'
        )
        booleanParam(
            name: 'MANUAL_PRODUCTION_DEPLOY',
            defaultValue: false,
            description: 'Explicit opt-in gate; automatic production deployment is disabled by default'
        )
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        PYTHONDONTWRITEBYTECODE = '1'
        PYTHONUNBUFFERED = '1'
        VENV_DIR = '.venv-ci'
        DOCKER_AVAILABLE = 'false'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script {
                    if (isUnix()) {
                        sh 'echo "Workspace checked out at $(pwd)"'
                    } else {
                        bat 'echo Workspace checked out at %CD%'
                    }
                }
            }
        }

        stage('Backend Dependency Installation') {
            steps {
                script {
                    if (isUnix()) {
                        sh '''
                            set -e
                            python3 -m venv "${VENV_DIR}"
                            . "${VENV_DIR}/bin/activate"
                            python -m pip install --upgrade pip wheel "setuptools<81"
                            pip install -r requirements.txt
                        '''
                    } else {
                        bat '''
                            python -m venv "%VENV_DIR%" || exit /b 1
                            call "%VENV_DIR%\\Scripts\\activate.bat" || exit /b 1
                            python -m pip install --upgrade pip wheel "setuptools<81" || exit /b 1
                            pip install -r requirements.txt || exit /b 1
                        '''
                    }
                }
            }
        }

        stage('Backend Tests') {
            steps {
                script {
                    if (isUnix()) {
                        sh '''
                            set -e
                            . "${VENV_DIR}/bin/activate"
                            python -m compileall -q backend
                            PYTHONPATH=backend python -c "from main import app; paths = app.openapi()['paths']; assert '/api/health' in paths and '/metrics' in paths"
                            pytest tests/ -v --junitxml=test-results/backend-junit.xml
                        '''
                    } else {
                        bat '''
                            call "%VENV_DIR%\\Scripts\\activate.bat" || exit /b 1
                            python -m compileall -q backend || exit /b 1
                            set PYTHONPATH=backend
                            python -c "from main import app; paths = app.openapi()['paths']; assert '/api/health' in paths and '/metrics' in paths" || exit /b 1
                            pytest tests/ -v --junitxml=test-results/backend-junit.xml || exit /b 1
                        '''
                    }
                }
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'test-results/backend-junit.xml'
                }
            }
        }

        stage('Frontend Dependency Installation') {
            steps {
                dir('frontend') {
                    script {
                        if (isUnix()) {
                            sh 'npm ci'
                        } else {
                            bat 'call npm ci'
                        }
                    }
                }
            }
        }

        stage('Frontend Build') {
            steps {
                dir('frontend') {
                    script {
                        if (isUnix()) {
                            sh '''
                                set -e
                                npm run --if-present lint
                                npm run build
                            '''
                        } else {
                            bat '''
                                call npm run --if-present lint || exit /b 1
                                call npm run build || exit /b 1
                            '''
                        }
                    }
                }
            }
        }

        stage('Docker Image Build') {
            when {
                expression { params.ENABLE_DOCKER_VALIDATION }
            }
            steps {
                script {
                    def dockerStatus = 1
                    if (isUnix()) {
                        dockerStatus = sh(script: 'command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1', returnStatus: true)
                    } else {
                        dockerStatus = bat(script: 'where docker >nul 2>&1 && docker info >nul 2>&1', returnStatus: true)
                    }

                    if (dockerStatus == 0) {
                        env.DOCKER_AVAILABLE = 'true'
                        if (isUnix()) {
                            sh '''
                                set -e
                                docker build -f backend/Dockerfile -t smart-attendance-backend:${BUILD_NUMBER} .
                                docker build -f frontend/Dockerfile -t smart-attendance-frontend:${BUILD_NUMBER} ./frontend
                            '''
                        } else {
                            bat '''
                                docker build -f backend/Dockerfile -t smart-attendance-backend:%BUILD_NUMBER% . || exit /b 1
                                docker build -f frontend/Dockerfile -t smart-attendance-frontend:%BUILD_NUMBER% ./frontend || exit /b 1
                            '''
                        }
                    } else {
                        env.DOCKER_AVAILABLE = 'false'
                        echo '[SKIPPED] Docker Engine is unavailable or not running on this Jenkins agent.'
                    }
                }
            }
        }

        stage('Deployment Validation') {
            steps {
                script {
                    echo 'Validating runtime prerequisites without touching production database (backend/attendance.db)...'
                    if (env.DOCKER_AVAILABLE == 'true') {
                        def createdTempEnv = false
                        if (!fileExists('backend/.env')) {
                            if (isUnix()) {
                                sh 'cp backend/.env.example backend/.env'
                            } else {
                                bat 'copy /Y backend\\.env.example backend\\.env'
                            }
                            createdTempEnv = true
                        }
                        try {
                            if (params.USE_JENKINS_TELEGRAM_CREDENTIAL) {
                                withCredentials([string(credentialsId: 'smart-attendance-telegram-token', variable: 'TELEGRAM_BOT_TOKEN')]) {
                                    if (isUnix()) {
                                        sh 'docker compose config -q'
                                    } else {
                                        bat 'docker compose config -q'
                                    }
                                }
                            } else {
                                if (isUnix()) {
                                    sh 'docker compose config -q'
                                } else {
                                    bat 'docker compose config -q'
                                }
                            }
                        } finally {
                            if (createdTempEnv) {
                                if (isUnix()) {
                                    sh 'rm -f backend/.env'
                                } else {
                                    bat 'del /F /Q backend\\.env'
                                }
                            }
                        }
                    } else {
                        echo '[INFO] Skipping Docker Compose validation because Docker Engine is unavailable.'
                    }

                    if (!params.MANUAL_PRODUCTION_DEPLOY) {
                        echo '[INFO] Automatic production deployment is disabled (MANUAL_PRODUCTION_DEPLOY=false).'
                    } else {
                        echo '[HOLD] Manual production deployment requires explicit approval and target environment configuration.'
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                if (isUnix()) {
                    sh 'rm -rf "${VENV_DIR}" test-results'
                } else {
                    bat 'if exist "%VENV_DIR%" rmdir /S /Q "%VENV_DIR%" & if exist test-results rmdir /S /Q test-results'
                }
            }
        }
        success {
            echo 'Smart Attendance CI pipeline completed successfully.'
        }
        failure {
            echo 'Smart Attendance CI pipeline failed. Check test or build logs.'
        }
    }
}
