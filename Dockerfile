# Step 1: Base image
FROM public.ecr.aws/lambda/python:3.11

# Step 2: Install Java (Required for the local LanguageTool server)
RUN yum install -y gcc gcc-c++ python3-devel

# Step 3: Copy requirements and install them
COPY requirements.txt ${LAMBDA_TASK_ROOT}
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Step 4: Tell the library to save its downloads inside our current folder
ENV XDG_CACHE_HOME=/var/task/.cache


# Step 6: Copy the rest of your application code
COPY . ${LAMBDA_TASK_ROOT}

# Step 7: Boot up Mangum
CMD [ "app.handler" ]