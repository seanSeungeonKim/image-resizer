# Terraform variables for mobile image resizer deployment

# AWS Configuration
aws_region = "us-east-1"
environment = "dev"

# Lambda Configuration (mobile-optimized)
lambda_memory_size = 1024  # 1GB RAM for image processing
lambda_timeout = 30        # 30 seconds for mobile response times

# You can override these for different environments:
# 
# For staging:
# environment = "staging"
# lambda_memory_size = 1536
# lambda_timeout = 60
#
# For production:  
# environment = "prod"
# lambda_memory_size = 2048
# lambda_timeout = 300
