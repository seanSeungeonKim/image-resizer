#!/bin/bash
# Deploy mobile image resizer to AWS using Terraform

set -e  # Exit on any error

echo "🚀 Mobile Image Resizer - AWS Deployment"
echo "========================================"

# Check prerequisites
echo "🔍 Checking prerequisites..."

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not installed. Please install: https://aws.amazon.com/cli/"
    exit 1
fi

# Check Terraform
if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform not installed. Please install: https://terraform.io"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured. Run: aws configure"
    echo "   Or set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY"
    exit 1
fi

echo "✅ Prerequisites check passed"

# Get AWS account info
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region || echo "us-east-1")

echo "📊 Deployment info:"
echo "   AWS Account: $AWS_ACCOUNT"
echo "   AWS Region: $AWS_REGION"
echo "   Environment: dev"

# Navigate to terraform directory
cd terraform

echo ""
echo "🏗️  Initializing Terraform..."
terraform init

echo ""
echo "📋 Planning deployment..."
terraform plan -var="aws_region=$AWS_REGION"

echo ""
echo "🚀 Deploying infrastructure..."
read -p "Deploy to AWS? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    terraform apply -var="aws_region=$AWS_REGION" -auto-approve
    
    echo ""
    echo "🎉 Deployment completed!"
    
    # Get outputs
    API_URL=$(terraform output -raw api_gateway_url)
    LAMBDA_NAME=$(terraform output -raw lambda_function_name)
    
    echo ""
    echo "📊 Deployment Results:"
    echo "   API Gateway URL: $API_URL"
    echo "   Lambda Function: $LAMBDA_NAME"
    echo ""
    echo "🧪 Test endpoints:"
    echo "   Health: $API_URL/health"
    echo "   Resize: $API_URL/resize"
    echo ""
    echo "💡 Next steps:"
    echo "   1. Test: python test_deployed_api.py"
    echo "   2. Monitor: aws logs tail /aws/lambda/$LAMBDA_NAME --follow"
    echo "   3. Cleanup: terraform destroy (when done)"
    
else
    echo "❌ Deployment cancelled"
fi
