# Mobile Image Resizer - Terraform Infrastructure
# Production-ready serverless image processing for mobile apps

# Terraform configuration moved to versions.tf

# Configure AWS Provider
provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "mobile-image-resizer"
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = "sean-kim"
    }
  }
}

# Variables
variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "lambda_memory_size" {
  description = "Lambda memory size in MB"
  type        = number
  default     = 1024
}

variable "lambda_timeout" {
  description = "Lambda timeout in seconds"
  type        = number
  default     = 30
}

# Create deployment package
data "archive_file" "lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/lambda_deployment.zip"
  
  source {
    content = file("../lambda_test_simple.py")
    filename = "lambda_function.py"  # AWS Lambda expects this name
  }
  
  source {
    content = "# No dependencies for test version"
    filename = "requirements.txt"
  }
}

# IAM Role for Lambda
resource "aws_iam_role" "lambda_role" {
  name = "mobile-image-resizer-lambda-role-${var.environment}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "mobile-image-resizer-lambda-role"
  }
}

# IAM Policy for Lambda (CloudWatch Logs)
resource "aws_iam_role_policy" "lambda_policy" {
  name = "mobile-image-resizer-lambda-policy-${var.environment}"
  role = aws_iam_role.lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:${var.aws_region}:*:*"
      }
    ]
  })
}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/mobile-image-resizer-${var.environment}"
  retention_in_days = 14
  
  tags = {
    Name = "mobile-image-resizer-logs"
  }
}

# Lambda Function
resource "aws_lambda_function" "image_resizer" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = "mobile-image-resizer-${var.environment}"
  role            = aws_iam_role.lambda_role.arn
  handler         = "lambda_function.lambda_handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime         = "python3.9"
  memory_size     = var.lambda_memory_size
  timeout         = var.lambda_timeout

  environment {
    variables = {
      ENVIRONMENT = var.environment
      LOG_LEVEL   = "INFO"
    }
  }

  depends_on = [
    aws_iam_role_policy.lambda_policy,
    aws_cloudwatch_log_group.lambda_logs,
  ]

  tags = {
    Name = "mobile-image-resizer"
  }
}

# API Gateway
resource "aws_api_gateway_rest_api" "image_resizer_api" {
  name = "mobile-image-resizer-api-${var.environment}"
  description = "Mobile image resizer API for HEIC, JPEG, PNG processing"
  
  endpoint_configuration {
    types = ["REGIONAL"]
  }
  
  tags = {
    Name = "mobile-image-resizer-api"
  }
}

# API Gateway Resource - /resize
resource "aws_api_gateway_resource" "resize_resource" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  parent_id   = aws_api_gateway_rest_api.image_resizer_api.root_resource_id
  path_part   = "resize"
}

# API Gateway Method - POST /resize
resource "aws_api_gateway_method" "resize_post" {
  rest_api_id   = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id   = aws_api_gateway_resource.resize_resource.id
  http_method   = "POST"
  authorization = "NONE"
}

# API Gateway Integration
resource "aws_api_gateway_integration" "resize_integration" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id = aws_api_gateway_resource.resize_resource.id
  http_method = aws_api_gateway_method.resize_post.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.image_resizer.invoke_arn
}

# API Gateway Resource - /health
resource "aws_api_gateway_resource" "health_resource" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  parent_id   = aws_api_gateway_rest_api.image_resizer_api.root_resource_id
  path_part   = "health"
}

# API Gateway Method - GET /health  
resource "aws_api_gateway_method" "health_get" {
  rest_api_id   = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id   = aws_api_gateway_resource.health_resource.id
  http_method   = "GET"
  authorization = "NONE"
}

# Health Integration
resource "aws_api_gateway_integration" "health_integration" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id = aws_api_gateway_resource.health_resource.id
  http_method = aws_api_gateway_method.health_get.http_method

  integration_http_method = "POST"
  type                    = "AWS_PROXY"
  uri                     = aws_lambda_function.image_resizer.invoke_arn
}

# CORS for mobile apps - OPTIONS method for /resize
resource "aws_api_gateway_method" "resize_options" {
  rest_api_id   = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id   = aws_api_gateway_resource.resize_resource.id
  http_method   = "OPTIONS"
  authorization = "NONE"
}

resource "aws_api_gateway_integration" "resize_options_integration" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id = aws_api_gateway_resource.resize_resource.id
  http_method = aws_api_gateway_method.resize_options.http_method
  type        = "MOCK"

  request_templates = {
    "application/json" = "{\"statusCode\": 200}"
  }
}

resource "aws_api_gateway_method_response" "resize_options_response" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id = aws_api_gateway_resource.resize_resource.id
  http_method = aws_api_gateway_method.resize_options.http_method
  status_code = "200"

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = true
    "method.response.header.Access-Control-Allow-Methods" = true
    "method.response.header.Access-Control-Allow-Origin"  = true
  }
}

resource "aws_api_gateway_integration_response" "resize_options_integration_response" {
  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  resource_id = aws_api_gateway_resource.resize_resource.id
  http_method = aws_api_gateway_method.resize_options.http_method
  status_code = aws_api_gateway_method_response.resize_options_response.status_code

  response_parameters = {
    "method.response.header.Access-Control-Allow-Headers" = "'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token'"
    "method.response.header.Access-Control-Allow-Methods" = "'GET,OPTIONS,POST,PUT'"
    "method.response.header.Access-Control-Allow-Origin"  = "'*'"
  }
}

# Lambda permission for API Gateway
resource "aws_lambda_permission" "api_gateway_invoke" {
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.image_resizer.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_api_gateway_rest_api.image_resizer_api.execution_arn}/*/*"
}

# API Gateway Deployment
resource "aws_api_gateway_deployment" "image_resizer_deployment" {
  depends_on = [
    aws_api_gateway_integration.resize_integration,
    aws_api_gateway_integration.health_integration,
    aws_api_gateway_integration.resize_options_integration
  ]

  rest_api_id = aws_api_gateway_rest_api.image_resizer_api.id
  stage_name  = var.environment

  # Force redeployment on configuration changes
  triggers = {
    redeployment = sha1(jsonencode([
      aws_api_gateway_resource.resize_resource.id,
      aws_api_gateway_method.resize_post.id,
      aws_api_gateway_integration.resize_integration.id,
      aws_api_gateway_resource.health_resource.id,
      aws_api_gateway_method.health_get.id,
      aws_api_gateway_integration.health_integration.id,
    ]))
  }

  lifecycle {
    create_before_destroy = true
  }
}

# Outputs
output "api_gateway_url" {
  description = "URL of the API Gateway for mobile apps"
  value       = "https://${aws_api_gateway_rest_api.image_resizer_api.id}.execute-api.${var.aws_region}.amazonaws.com/${var.environment}"
}

output "lambda_function_name" {
  description = "Name of the deployed Lambda function"
  value       = aws_lambda_function.image_resizer.function_name
}

output "lambda_function_arn" {
  description = "ARN of the deployed Lambda function"
  value       = aws_lambda_function.image_resizer.arn
}

output "resize_endpoint" {
  description = "Full URL for image resize endpoint"
  value       = "${aws_api_gateway_rest_api.image_resizer_api.id}.execute-api.${var.aws_region}.amazonaws.com/${var.environment}/resize"
}

output "health_endpoint" {
  description = "Full URL for health check endpoint"
  value       = "${aws_api_gateway_rest_api.image_resizer_api.id}.execute-api.${var.aws_region}.amazonaws.com/${var.environment}/health"
}
