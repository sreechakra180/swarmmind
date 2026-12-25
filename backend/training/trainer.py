"""LoRA/QLoRA fine-tuning trainer using PEFT."""

from __future__ import annotations

import os
import time
import uuid
import structlog

from backend.config import get_settings

logger = structlog.get_logger(__name__)


class LoRATrainer:
    """Fine-tunes models using LoRA (Low-Rank Adaptation) via PEFT.

    Supports QLoRA when bitsandbytes is available.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._base_model = settings.training_base_model
        self._lora_rank = settings.training_lora_rank
        self._lora_alpha = settings.training_lora_alpha
        self._batch_size = settings.training_batch_size
        self._epochs = settings.training_epochs
        self._learning_rate = settings.training_learning_rate
        self._output_dir = "/tmp/swarmmind_models"

    async def train(
        self,
        dataset_path: str,
        output_name: str | None = None,
        epochs: int | None = None,
        learning_rate: float | None = None,
    ) -> dict:
        """Run LoRA fine-tuning on the given dataset.

        Returns training metrics and output path.
        """
        import asyncio

        job_id = str(uuid.uuid4())[:8]
        output_name = output_name or f"lora-{job_id}"
        output_path = os.path.join(self._output_dir, output_name)
        os.makedirs(output_path, exist_ok=True)

        epochs = epochs or self._epochs
        lr = learning_rate or self._learning_rate

        logger.info(
            "training_start",
            job_id=job_id,
            base_model=self._base_model,
            dataset=dataset_path,
            epochs=epochs,
        )

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            self._train_sync,
            dataset_path,
            output_path,
            epochs,
            lr,
            job_id,
        )

        logger.info("training_complete", job_id=job_id, loss=result.get("loss"))
        return result

    def _train_sync(
        self,
        dataset_path: str,
        output_path: str,
        epochs: int,
        learning_rate: float,
        job_id: str,
    ) -> dict:
        """Synchronous training loop (runs in thread pool)."""
        try:
            import torch
            from datasets import load_dataset
            from transformers import AutoModelForCausalLM, AutoTokenizer, TrainingArguments
            from peft import LoraConfig, get_peft_model, TaskType
            from trl import SFTTrainer
        except ImportError as e:
            logger.error("training_import_failed", error=str(e))
            return {
                "job_id": job_id,
                "status": "failed",
                "error": f"Missing dependency: {e}",
                "loss": None,
                "model_path": None,
            }

        start_time = time.monotonic()

        try:
            # Load dataset
            dataset = load_dataset("json", data_files=dataset_path, split="train")
            logger.info("dataset_loaded", rows=len(dataset))

            # Load tokenizer and model
            tokenizer = AutoTokenizer.from_pretrained(self._base_model)
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token

            model = AutoModelForCausalLM.from_pretrained(
                self._base_model,
                torch_dtype=torch.float16,
                device_map="auto",
                trust_remote_code=True,
            )

            # Configure LoRA
            lora_config = LoraConfig(
                task_type=TaskType.CAUSAL_LM,
                r=self._lora_rank,
                lora_alpha=self._lora_alpha,
                lora_dropout=0.05,
                target_modules=["q_proj", "v_proj", "k_proj", "o_proj"],
                bias="none",
            )

            model = get_peft_model(model, lora_config)
            trainable, total = model.get_nb_trainable_parameters()
            logger.info(
                "lora_configured",
                trainable_params=trainable,
                total_params=total,
                pct=f"{100 * trainable / total:.2f}%",
            )

            # Training arguments
            training_args = TrainingArguments(
                output_dir=output_path,
                num_train_epochs=epochs,
                per_device_train_batch_size=self._batch_size,
                learning_rate=learning_rate,
                warmup_steps=50,
                logging_steps=10,
                save_strategy="epoch",
                fp16=True,
                gradient_checkpointing=True,
                optim="adamw_torch",
                report_to="none",  # disable auto-reporting
            )

            # Format dataset for training
            def format_example(example):
                if "messages" in example:
                    text = tokenizer.apply_chat_template(
                        example["messages"], tokenize=False, add_generation_prompt=False
                    )
                elif "instruction" in example:
                    parts = [f"### Instruction:\n{example['instruction']}"]
                    if example.get("input"):
                        parts.append(f"### Input:\n{example['input']}")
                    parts.append(f"### Response:\n{example['output']}")
                    text = "\n\n".join(parts)
                else:
                    text = f"{example.get('prompt', '')}\n{example.get('completion', '')}"
                return {"text": text}

            formatted_dataset = dataset.map(format_example)

            # Train
            trainer = SFTTrainer(
                model=model,
                args=training_args,
                train_dataset=formatted_dataset,
                dataset_text_field="text",
                max_seq_length=2048,
                tokenizer=tokenizer,
            )

            train_result = trainer.train()

            # Save
            model.save_pretrained(output_path)
            tokenizer.save_pretrained(output_path)

            elapsed = time.monotonic() - start_time
            loss = train_result.training_loss if hasattr(train_result, "training_loss") else None

            return {
                "job_id": job_id,
                "status": "completed",
                "loss": loss,
                "model_path": output_path,
                "elapsed_seconds": round(elapsed, 1),
                "trainable_params": trainable,
                "total_params": total,
                "epochs": epochs,
            }

        except Exception as e:
            logger.error("training_failed", job_id=job_id, error=str(e))
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e),
                "loss": None,
                "model_path": None,
            }
