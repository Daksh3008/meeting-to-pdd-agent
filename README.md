# Meeting to PDD Agent

An automated system that converts meeting video recordings into enterprise-grade Process Definition Documents (PDD) in Microsoft Word format.

## Overview

The Meeting to PDD Agent processes video recordings of process walkthrough meetings and generates comprehensive PDDs that match enterprise automation standards. The system extracts audio, transcribes with speaker diarization, classifies content, extracts structured PDD data, generates flowcharts, catalogs applications and I/O, documents exceptions and business rules, and assembles the final Word document.

## Features

- **Audio Extraction**: Extract and preprocess audio from video files using FFmpeg
- **Speech Transcription**: High-quality transcription using Faster-Whisper
- **Speaker Diarization**: Identify and label different speakers using Pyannote.audio
- **Content Classification**: Classify segments into process steps, decisions, exceptions, etc.
- **Entity Extraction**: Extract applications, people, and business terms using spaCy
- **PDD Extraction**: Structured extraction of process steps, decisions, exceptions
- **Flowchart Generation**: Automatic Mermaid flowchart generation
- **Frame Extraction**: Screenshot extraction at key timestamps
- **Document Assembly**: Professional Word document generation
- **Validation**: Quality scoring and validation reporting

## Architecture

```
meeting-to-pdd-agent/
├── main.py                 # Entry point - orchestrates all tasks
├── config.py               # Configuration management with Pydantic
├── requirements.txt        # Python dependencies
├── src/
│   ├── core/               # Core infrastructure
│   │   ├── llm_manager.py  # LLM abstraction with fallback
│   │   ├── logger.py       # Centralized logging with Rich
│   │   └── exceptions.py   # Custom exceptions
│   ├── audio/              # Audio processing
│   ├── transcription/      # Speech transcription & diarization
│   ├── classification/     # Content classification
│   ├── extraction/         # PDD data extraction
│   ├── flowchart/          # Flowchart generation
│   ├── cataloging/         # Application & I/O cataloging
│   ├── exceptions/         # Exception & business rules
│   ├── frames/             # Frame extraction
│   ├── assembly/           # Document assembly
│   └── validation/         # Validation & quality scoring
├── tests/                  # Test suite
├── templates/              # Document templates
├── data/                   # Data directories
│   ├── input/              # Video uploads
│   ├── output/             # Generated PDDs
│   ├── intermediate/       # Temp files
│   └── models/             # Cached AI models
└── resources/              # Resource files
```

## Installation

### Prerequisites

- Python 3.10+
- FFmpeg
- CUDA (optional, for GPU acceleration)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd meeting-to-pdd-agent
```

2. Install dependencies:
```bash
make install
# or
pip install -r requirements.txt
```

3. Setup project directories:
```bash
make setup
```

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

## Configuration

Create a `.env` file with the following variables:

```env
# Azure OpenAI (Primary LLM)
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4

# Google Gemini (Fallback LLM)
GOOGLE_API_KEY=your_key
GEMINI_MODEL=gemini-1.5-flash

# Pyannote (Speaker Diarization)
PYANNOTE_AUTH_TOKEN=your_huggingface_token

# Processing Options
LOG_LEVEL=INFO
VALIDATION_ENABLED=true
INCLUDE_SCREENSHOTS=true
```

## Usage

### Process a Single Video

```bash
python main.py path/to/meeting.mp4 -o output/pdd.docx
```

### Process All Videos in a Directory

```bash
python main.py path/to/videos/ -o output/
```

### Using Make

```bash
# Process single file
make process FILE=path/to/video.mp4

# Process directory
make process-dir DIR=path/to/videos/
```

### Using Docker

```bash
# Build image
make docker-build

# Run container
make docker-run

# Or use docker-compose
docker-compose up
```

## API Usage

```python
from main import MeetingToPDDAgent

# Initialize agent
agent = MeetingToPDDAgent()

# Process video
result = agent.process(
    video_path="meeting.mp4",
    output_path="output/pdd.docx",
    metadata={
        "title": "Invoice Processing PDD",
        "author": "Process Analyst",
        "version": "1.0",
    }
)

print(f"PDD generated: {result}")
```

## LLM Fallback Chain

The system supports automatic fallback between LLM providers:

1. **Azure OpenAI** (primary)
2. **Google Gemini 1.5 Flash** (fallback)

Configure the fallback chain in your `.env`:
```env
FALLBACK_CHAIN=["azure", "gemini"]
```

## Processing Pipeline

1. **Audio Extraction**: Extract audio from video using FFmpeg
2. **Audio Preprocessing**: Noise reduction and normalization
3. **Transcription**: Speech-to-text with Faster-Whisper
4. **Speaker Diarization**: Identify speakers with Pyannote
5. **Content Classification**: Classify segments using LLM
6. **Entity Extraction**: Extract applications and terms
7. **PDD Extraction**: Structure process data
8. **Frame Extraction**: Capture screenshots
9. **Document Assembly**: Generate Word document
10. **Validation**: Quality checks and reporting

## Output Format

The generated PDD includes:

- **Process Overview**: Executive summary and scope
- **Process Flow**: Step-by-step process description
- **Detailed Steps**: Instructions, actors, applications
- **Application Catalog**: Systems and tools used
- **Inputs/Outputs**: Data flow documentation
- **Decision Points**: Conditional logic
- **Exception Handling**: Error scenarios
- **Business Rules**: Policies and constraints

## Development

### Running Tests

```bash
make test
make test-cov
```

### Code Quality

```bash
make lint
make format
make type-check
```

### Project Structure

```
├── src/
│   ├── core/           # Core infrastructure
│   ├── audio/          # Audio processing
│   ├── transcription/  # Speech transcription
│   ├── classification/ # Content classification
│   ├── extraction/     # PDD extraction
│   ├── flowchart/      # Flowchart generation
│   ├── cataloging/     # Application cataloging
│   ├── exceptions/     # Exception handling
│   ├── frames/         # Frame extraction
│   ├── assembly/       # Document assembly
│   └── validation/     # Validation
```

## Docker Support

### Build

```bash
docker build -t meeting-to-pdd-agent .
```

### Run

```bash
docker run --rm \
  --env-file .env \
  -v $(pwd)/data/input:/app/data/input \
  -v $(pwd)/data/output:/app/data/output \
  meeting-to-pdd-agent \
  data/input/meeting.mp4 -o data/output/
```

### Docker Compose

```bash
docker-compose up --build
```

## Troubleshooting

### FFmpeg not found

```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg

# Windows
choco install ffmpeg
```

### CUDA out of memory

Reduce batch size or use CPU:
```env
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

### Model download issues

Pre-download models:
```python
from faster_whisper import WhisperModel
model = WhisperModel("large-v3")
```

## License

[Your License Here]

## Contributing

[Contributing Guidelines]

## Support

[Support Information]
