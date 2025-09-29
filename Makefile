.PHONY: help annotation dataset qa qa-review tools train train-detector detection

UVICORN=poetry run uvicorn
PYTHON=poetry run python
HOST?=0.0.0.0

# Training parameters with defaults
CONFIG?=configs/default.yaml
CATALOG?=dataset/catalog.json
OUTPUT?=artifacts/checkpoints/detector.pt
EPOCHS?=
BATCH_SIZE?=

help:
	@echo "Available targets:"
	@echo "  make tool-annotator      # Launch Annotation Studio on port 8081"
	@echo "  make tool-data-explorer  # Launch Dataset Explorer on port 8082"
	@echo "  make tool-qa-reviewer    # Launch QA Review Console on port 8083"
	@echo "  make tool-detection      # Launch Detection Viewer on port 8084"
	@echo "  make all-tools           # Launch all tools simultaneously"
	@echo "  make train-detector      # Train the first-layer detector"
	@echo ""
	@echo "Training options (use as: make train-detector EPOCHS=10 BATCH_SIZE=4):"
	@echo "  CONFIG=<value>           # Configuration file path (default: $(CONFIG))"
	@echo "  CATALOG=<value>          # Dataset catalog path (default: $(CATALOG))"
	@echo "  OUTPUT=<value>           # Output checkpoint path (default: $(OUTPUT))"
	@echo "  EPOCHS=<number>          # Number of training epochs"
	@echo "  BATCH_SIZE=<number>      # Training batch size"

a: tool-annotator
tool-annotator:
	$(UVICORN) tools.annotation_studio.main:app --host $(HOST) --port 8081 --reload

# Alias for clarity with dash notation
qa: tool-qa-reviewer
tool-qa-reviewer:
	$(UVICORN) tools.qa_review_console.main:app --host $(HOST) --port 8083 --reload

de: tool-data-explorer
tool-data-explorer:
	$(UVICORN) tools.dataset_explorer.main:app --host $(HOST) --port 8082 --reload

detection: tool-detection
tool-detection:
	$(UVICORN) tools.detection_viewer.main:app --host $(HOST) --port 8084 --reload

# Launch all tools; each stays attached to the terminal. Use Ctrl+C to stop all.
all-tools:
	$(UVICORN) tools.annotation_studio.main:app --host $(HOST) --port 8081 --reload & \
	$(UVICORN) tools.dataset_explorer.main:app --host $(HOST) --port 8082 --reload & \
	$(UVICORN) tools.qa_review_console.main:app --host $(HOST) --port 8083 --reload & \
	$(UVICORN) tools.detection_viewer.main:app --host $(HOST) --port 8084 --reload & \
	wait

# Training targets
train: train-detector
train-detector:
	$(PYTHON) scripts/train_detector.py \
		--config $(CONFIG) \
		--catalog $(CATALOG) \
		--output $(OUTPUT) \
		$(if $(EPOCHS),--epochs $(EPOCHS)) \
		$(if $(BATCH_SIZE),--batch-size $(BATCH_SIZE))
