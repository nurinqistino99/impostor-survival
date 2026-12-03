# Llama-3.1-8B-triage-RaiYin: Customer-Message Triage

A fine-tuned Llama 3.1 8B Instruct that reads a customer message from a Malaysian online shop and returns a short triage record.
Fine-tuned with QLoRA using Unsloth Studio. Built with Llama.

**Model:** [nurinqistino/Llama-3.1-8B-triage-RaiYin on Hugging Face](https://huggingface.co/nurinqistino/Llama-3.1-8B-triage-RaiYin) · **GGUF:** [download](https://huggingface.co/nurinqistino/Llama-3.1-8B-triage-RaiYin-GGUF)

## Contents
- [Overview](#overview)
- [Results](#results)
- [Quick start](#quick-start)
- [Dataset](#dataset)
- [Training](#training)
- [Evaluation](#evaluation)
- [Repository structure](#repository-structure)
- [Limitations](#limitations)
- [License](#license)

## Overview
A shop gets many customer messages, and someone has to decide which ones need a person first. This model reads one message (English, Malay or mixed) and labels its topic, how urgent it is, and whether a person must answer. The fine-tune makes it follow the shop's labelling rules and answer with only JSON, which the base model does not do reliably.

**Input**
```
My parcel never arrived and I was charged twice.
```

**Output**
```json
{"category": "delivery", "urgency": "medium", "needs_human": false}
```

| Field | Values |
|---|---|
| `category` | delivery, refund_return, product_fault, payment_billing, account_access, general_enquiry |
| `urgency` | low, medium, high |
| `needs_human` | true, false |

## Results
Final model score: **78%** (all three fields correct).

Measured on <number> held-out examples that were not used in training.

| Model | All three correct | Category | Urgency | needs_human recall | JSON only |
|---|---|---|---|---|---|
| Llama 3.1 8B Instruct (untuned) | <>% | <>% | <>% | <>% | <>% |
| **Llama-3.1-8B-triage-RaiYin** | 78% | <>% | <>% | <>% | <>% |

We also built our own test set of 180 messages (120 standard, 60 hard) so we could compare runs on the same examples. Hard cases are Malay, two issues in one message, sarcasm, and messages that give orders to the model.

## Quick start
Use the system prompt in [`data/system_prompt.txt`](data/system_prompt.txt) and temperature 0.

### Download
```bash
pip install -U huggingface_hub
hf download nurinqistino/Llama-3.1-8B-triage-RaiYin --local-dir model
```

### Option 1: Python with Unsloth
```python
from unsloth import FastLanguageModel

model, tokenizer = FastLanguageModel.from_pretrained("model", max_seq_length=4096, load_in_4bit=True)
FastLanguageModel.for_inference(model)

messages = [
    {"role": "system", "content": open("data/system_prompt.txt", encoding="utf-8").read().strip()},
    {"role": "user", "content": "My parcel never arrived and I was charged twice."},
]
inputs = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt").to(model.device)
output = model.generate(input_ids=inputs, max_new_tokens=64, do_sample=False)
print(tokenizer.decode(output[0][inputs.shape[1]:], skip_special_tokens=True))
```

### Option 2: Ollama
Download the GGUF file and its `Modelfile` from the GGUF repository, then:
```bash
hf download nurinqistino/Llama-3.1-8B-triage-RaiYin-GGUF --local-dir gguf
cd gguf
ollama create triage -f Modelfile
ollama run triage "My parcel never arrived and I was charged twice."
```
The `Modelfile` we used is in [`serving/`](serving/).

### Requirements
| Option | Hardware | Tested version |
|---|---|---|
| Unsloth | NVIDIA GPU, 16 GB VRAM | Tested on a Colab T4 |
| Ollama | CPU or GPU, about 18 GB memory (the F16 file is 16 GB) | <version> |

## Dataset

| Split | File | Examples | Source | Languages |
|---|---|---|---|---|
| Train | `data/finalized_datasets.jsonl` | 490 | Class data plus rows we added | English, Malay |
| Evaluation (ours) | `data/finalized_eval_datasets.jsonl` | 180 | Written by us | English, Malay |
| Test (class) | `data/test_raw.jsonl` | 50 | Class data | English, Malay |

**Label distribution (training set)**

| urgency: low | medium | high | needs_human: true | false |
|---|---|---|---|---|
| 156 | 225 | 109 | 175 | 315 |

Categories in the training set: refund_return 96, delivery 82, product_fault 81, payment_billing 81, general_enquiry 79, account_access 71.

**Format.** The training and evaluation files use chat format (system, user, assistant). `data/eval_v1_test.jsonl` holds the same 180 evaluation messages in the plain format that `auto_eval.py` reads:
```json
{"id": "E001", "message": "...", "category": "delivery", "urgency": "low", "needs_human": false, "slice": "standard"}
```

- **Collection and labelling:** the 157 rows in `train_raw.jsonl` are class data. The other rows were added over several rounds. They were drafted with AI help, then checked by us against the labelling guide.
- **Cleaning:** we removed duplicate messages, checked that high urgency is always `needs_human: true` and low is always `false`, and checked that no training message appears in either test set.
- **Labelling rules:** the same rules as the class guide (category, urgency and `needs_human`). See [`data/NOTES.md`](data/NOTES.md).
- **Data licence:** class data is from this course. Our own rows are CC BY 4.0.

## Training

### Method and justification
**Chosen method:** QLoRA (supervised fine-tuning with a 4-bit base model).

| Option considered | For | Against | Chosen? |
|---|---|---|---|
| Full fine-tuning | Can change the whole model | Needs far more memory, and easy to overfit 490 examples | No |
| LoRA | Small adapter, fast | Base model in 16-bit uses more memory | No |
| QLoRA | Fits in 16 GB VRAM, small adapter, fast | Slight quality loss from the 4-bit base | **Yes** |

**Why this method:** the task has a short, fixed output and we had about 500 examples and one 16 GB GPU. QLoRA trains in a few minutes on that card and the adapter is small enough to share.

**Base model and why:** Llama 3.1 8B Instruct. It already follows instructions, it handles some Malay, and it is small enough to run locally.

**Evidence:** across our rounds, adding examples that target hard cases (Malay, repeat contact, refunds near 14 days) raised the needs_human recall and the hard-case score. We would pick full fine-tuning only with a much larger dataset and more memory.

### Settings

| Setting | Value |
|---|---|
| Base model | unsloth/Llama-3.1-8B-Instruct |
| Method | QLoRA, trained on the assistant answer |
| Quantisation during training | 4-bit |
| Tool | Unsloth Studio |
| Epochs / steps | 3 epochs, 186 steps |
| Learning rate | 2e-4 (linear schedule) |
| Batch size | 2, gradient accumulation 4 (effective 8) |
| Adapter settings | rank 32, alpha 32, dropout 0, all linear layers (q, k, v, o, gate, up, down) |
| Optimizer | AdamW 8-bit, weight decay 0.001 |
| Max sequence length | 2048 |
| Hardware | NVIDIA GeForce RTX 5080, 16 GB VRAM |
| Training time | <> |

Screenshots of the settings are in [`config/`](config/).

### Training curves
| Training loss | Evaluation loss |
|---|---|
| ![Training loss](assets/train_loss.png) | ![Evaluation loss](assets/eval_loss.png) |

Training loss drops fast in the first 40 steps, from about 0.4 to under 0.1, and ends near 0.02. Evaluation loss falls from about 0.064 to about 0.015 with a small bump around step 110, and does not rise at the end, so we saw no clear overfitting. All four graphs are in [`assets/training_graphs.png`](assets/training_graphs.png).

### Reproduce
```bash
git clone https://github.com/<your-name>/<repo>.git
cd <repo>
pip install -r requirements.txt
```
Training was done in Unsloth Studio, not a script. In the Train tab:
1. Choose `unsloth/Llama-3.1-8B-Instruct`, method QLoRA.
2. Upload `data/finalized_datasets.jsonl` as the dataset.
3. Set the values in the Settings table above.
4. Start training, then export the LoRA adapter (and the GGUF if you want Ollama).

## Evaluation
```bash
python tools/auto_eval.py --test data/eval_v1_test.jsonl --ollama triage --out results
```
To compare with the untuned model, run the same command on `llama3.1:8b`, save its predictions, and pass them with `--base-pred`. The report and predictions are in [`results/`](results/).

**Error analysis**

| Message | Expected | Predicted | Why |
|---|---|---|---|
| <> | <> | <> | <> |
| <> | <> | <> | <> |

## Repository structure
```
.
├── README.md
├── LICENSE
├── requirements.txt
├── assets/       training graphs
├── config/       training settings (screenshots)
├── data/         datasets and system prompt
├── tools/        evaluation scripts (auto_eval.py, score.py)
├── serving/      Modelfile
└── results/      predictions and reports
```

## Limitations
- Hard cases are the weakest part, such as two issues in one message, sarcasm and Malay slang.
- The training set is small (490 rows), so unusual wording can fool it.
- Malay and mixed-language messages were seen less often than English ones.
- It can miss a case that needs a person, so a human should review its output.
- Not for decisions without human review. A wrong urgency could delay help for a customer with a real safety or fraud problem.
- Trained and tested on made-up shop messages only.

## License
- Code: MIT (see `LICENSE`).
- Model: built on Llama 3.1 and subject to the [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE). **Built with Llama.** A copy of the licence and a `Notice` file are in the Hugging Face repository.
- Data: class data from this course; our own rows are CC BY 4.0.

## Acknowledgements
Unsloth and Hugging Face TRL, and the Llama 3.1 team at Meta.

## Authors
Nurin Qistina ([@nurinqistino](https://github.com/nurinqistino))
