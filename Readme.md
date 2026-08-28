# Serverless FastAPI Document Processor

This project is a FastAPI application designed to run on AWS Lambda via Docker. It provides high-performance document processing capabilities (such as PDF unlocking and PDF-to-Word conversion) without requiring a traditional always-on server.

## 🏗 Architecture
* **Framework:** FastAPI
* **Serverless Adapter:** Mangum (translates AWS Lambda events into FastAPI HTTP requests)
* **Containerization:** Docker (AWS Lambda Python 3.11 Base Image)
* **Hosting:** AWS ECR (Elastic Container Registry) & AWS Lambda
* **Core Libraries:** `PyMuPDF`, `pdf2docx`, `scikit-learn`

## ⚠️ Important Architectural Constraints

Due to the strict nature of AWS Lambda, this project uses specific workarounds:

1. **Read-Only File System:** AWS Lambda only allows write access to the `/tmp/` directory (max 512MB). All file processing (like saving uploaded PDFs and generating `.docx` files) must occur inside `/tmp/` and be deleted immediately after the request to prevent memory crashes.
2. **Missing C-Compilers (`cc` / `gcc`):** To keep the Docker image lightweight and fast, C-compilers are not installed. Therefore, heavy data science and PDF libraries **must** be pinned to specific, highly stable versions that provide pre-compiled Linux binaries (wheels). 
   * *Do not blindly update `numpy`, `scipy`, `scikit-learn`, or `PyMuPDF` without verifying pre-compiled wheel availability.*

---

## 🚀 Deployment Guide

This project is deployed to AWS **Europe (Stockholm) `eu-north-1`** using the AWS CLI and Docker.

### Prerequisites
* Docker installed and running on your local machine.
* AWS CLI installed and configured with your credentials.
* An existing ECR Repository named `fastapi-lambda-app`.
* An existing AWS Lambda function configured to use Container Images.

### Deployment Steps

Run the following commands in your terminal from the root directory of this project (where the `Dockerfile` is located).

#### 1. Rebuild the Docker Image locally
Burns your latest Python code into a fresh Docker container.
```bash
docker build -t fastapi-lambda-app .