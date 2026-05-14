FROM public.ecr.aws/lambda/python:3.11

# Install system dependencies for WeasyPrint
RUN yum install -y \
    pango \
    pango-devel \
    gdk-pixbuf2 \
    cairo \
    cairo-devel \
    libffi-devel \
    && yum clean all

# Copy requirements and install Python deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ${LAMBDA_TASK_ROOT}/
COPY templates/ ${LAMBDA_TASK_ROOT}/templates/

# Set the handler
CMD ["handler.handler"]
