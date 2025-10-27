#!/usr/bin/env python3
"""
Run Swagger UI for API testing
"""
import os
import sys
import subprocess
import re

ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"

def get_api_id():
    """Get API Gateway ID"""
    try:
        result = subprocess.run(
            [
                "aws", "--endpoint-url", ENDPOINT,
                "apigateway", "get-rest-apis",
                "--region", REGION,
                "--query", "items[0].id",
                "--output", "text"
            ],
            capture_output=True,
            text=True,
            check=True
        )
        api_id = result.stdout.strip()
        if api_id and api_id != "None":
            return api_id
    except:
        pass
    return None

def update_swagger_file(api_id):
    """Update swagger.yaml with actual API ID"""
    swagger_path = "swagger.yaml"
    
    if not os.path.exists(swagger_path):
        print("❌ swagger.yaml not found!")
        return False
    
    # Read file
    with open(swagger_path, 'r') as f:
        content = f.read()
    
    # Replace API_ID
    updated = re.sub(
        r'default:\s*YOUR_API_ID_HERE',
        f'default: {api_id}',
        content
    )
    
    # Write back
    with open(swagger_path, 'w') as f:
        f.write(updated)
    
    return True

def main():
    """Main function"""
    print("="*60)
    print("  SWAGGER UI FOR IMAGE SERVICE API")
    print("="*60)
    print()
    
    # Get API ID
    api_id = get_api_id()
    
    if not api_id:
        print("❌ No API Gateway found!")
        print()
        print("Please run setup first:")
        print("  bash scripts/setup_localstack.sh")
        print("  python scripts/deploy_lambda.py")
        print("  bash scripts/quick_setup_api.sh")
        sys.exit(1)
    
    print(f"✅ API Gateway ID: {api_id}")
    print()
    
    # Update swagger.yaml
    if update_swagger_file(api_id):
        print("✅ Updated swagger.yaml with API ID")
    else:
        sys.exit(1)
    
    print()
    print("Starting Swagger UI...")
    print()
    print("Swagger UI will be available at:")
    print("  http://localhost:8080")
    print()
    print("API Base URL:")
    print(f"  http://localhost:4566/restapis/{api_id}/dev/_user_request_")
    print()
    print("Press Ctrl+C to stop")
    print()
    
    # Get absolute path to swagger.yaml
    swagger_abs_path = os.path.abspath("swagger.yaml")
    
    # Run Swagger UI in Docker
    try:
        subprocess.run(
            [
                "docker", "run",
                "-p", "8080:8080",
                "-e", "SWAGGER_JSON=/swagger/swagger.yaml",
                "-v", f"{swagger_abs_path}:/swagger/swagger.yaml",
                "swaggerapi/swagger-ui"
            ],
            check=True
        )
    except KeyboardInterrupt:
        print("\n\n✅ Swagger UI stopped")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()
