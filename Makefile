.PHONY: help annotation dataset qa qa-review tools

UVICORN=poetry run uvicorn
HOST?=0.0.0.0

help:
	@echo "Available targets:"
	@echo "  make annotation   # Launch Annotation Studio on port 8081"
	@echo "  make dataset      # Launch Dataset Explorer on port 8082"
	@echo "  make qa           # Launch QA Review Console on port 8083"
	@echo "  make tools        # Launch all tools simultaneously"

annotation:
	$(UVICORN) tools.annotation_studio.main:app --host $(HOST) --port 8081 --reload

# Alias for clarity with dash notation
qa-review: qa

qa:
	$(UVICORN) tools.qa_review_console.main:app --host $(HOST) --port 8083 --reload

dataset:
	$(UVICORN) tools.dataset_explorer.main:app --host $(HOST) --port 8082 --reload

# Launch all tools; each stays attached to the terminal. Use Ctrl+C to stop all.
tools:
	$(UVICORN) tools.annotation_studio.main:app --host $(HOST) --port 8081 --reload & \
	$(UVICORN) tools.dataset_explorer.main:app --host $(HOST) --port 8082 --reload & \
	$(UVICORN) tools.qa_review_console.main:app --host $(HOST) --port 8083 --reload & \
	wait
