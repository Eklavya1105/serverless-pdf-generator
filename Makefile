.PHONY: build test lint run-local clean

build:
	docker build -t pdf-generator .

test:
	pytest tests/ -v

lint:
	ruff check src/
	ruff format --check src/

format:
	ruff format src/

run-local:
	docker run -p 9000:8080 \
		-e S3_BUCKET=pdf-generator-output \
		-e AWS_ACCESS_KEY_ID=$${AWS_ACCESS_KEY_ID} \
		-e AWS_SECRET_ACCESS_KEY=$${AWS_SECRET_ACCESS_KEY} \
		-e AWS_REGION=us-east-1 \
		pdf-generator

invoke-local:
	curl -X POST http://localhost:9000/2015-03-31/functions/function/invocations \
		-H "Content-Type: application/json" \
		-d '{"path":"/generate","httpMethod":"POST","body":"{\"template\":\"invoice\",\"data\":{\"company\":\"Acme Corp\",\"items\":[{\"name\":\"Widget\",\"qty\":5,\"price\":9.99}],\"total\":49.95}}"}'

health-local:
	curl -X POST http://localhost:9000/2015-03-31/functions/function/invocations \
		-d '{"path":"/health","httpMethod":"GET"}'

tf-init:
	cd terraform && terraform init

tf-plan:
	cd terraform && terraform plan -var-file=environments/dev.tfvars

tf-apply:
	cd terraform && terraform apply -var-file=environments/dev.tfvars

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
