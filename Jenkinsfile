pipeline {
  agent any
  environment {
    AWS_REGION = 'us-east-1'
    ECR_REPO = 'cloudtask'
    CLUSTER = 'cloudtask-eks'
    PIPELINE = 'cloudtask-cd'
  }
  stages {
    stage('Checkout') { steps { checkout scm } }
    stage('Unit tests') {
      steps { sh 'python3 -m pip install -r requirements.txt && python3 -m unittest test_app.py' }
    }
    stage('SonarQube') {
      steps { withSonarQubeEnv('sonarqube') { sh 'sonar-scanner -Dsonar.projectKey=cloudtask -Dsonar.sources=.' } }
    }
    stage('Build') { steps { sh 'docker build -t cloudtask:$BUILD_NUMBER .' } }
    stage('Trivy') { steps { sh 'trivy image --exit-code 1 --severity HIGH,CRITICAL --ignore-unfixed cloudtask:$BUILD_NUMBER' } }
    stage('Push and deploy') {
      when { branch 'main' }
      steps {
        sh """
          set -eu
          ACCOUNT=\$(aws sts get-caller-identity --query Account --output text)
          REGISTRY=\$ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com
          IMAGE=\$REGISTRY/$ECR_REPO:$BUILD_NUMBER
          aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin \$REGISTRY
          docker tag cloudtask:$BUILD_NUMBER \$IMAGE
          docker push \$IMAGE
          mkdir -p artifact
          cp k8s/namespace.yaml k8s/ingress.yaml buildspec.yml artifact/
          sed "s|IMAGE_PLACEHOLDER|\$IMAGE|g" k8s/deployment.yaml > artifact/deployment.yaml
          cd artifact && zip -r ../deployment.zip . && cd ..
          aws s3 cp deployment.zip s3://$ARTIFACT_BUCKET/cloudtask/source.zip
          aws codepipeline start-pipeline-execution --name $PIPELINE
        """
      }
    }
  }
}
