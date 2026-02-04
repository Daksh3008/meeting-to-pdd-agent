# Meeting to PDD Agent - Project Summary

## Overview
A complete automated system that converts meeting video recordings into enterprise-grade Process Definition Documents (PDD) in Microsoft Word format.

## Project Structure

### Configuration Files
| File | Description |
|------|-------------|
| `config.py` | Pydantic-based configuration management |
| `.env.example` | Environment variables template |
| `requirements.txt` | Production dependencies |
| `requirements-dev.txt` | Development dependencies |
| `.gitignore` | Git ignore patterns |

### Core Infrastructure (`src/core/`)
| File | Description |
|------|-------------|
| `llm_manager.py` | LLM abstraction with Azure OpenAI + Gemini fallback |
| `logger.py` | Centralized logging with Rich console output |
| `exceptions.py` | Custom exception hierarchy |
| `__init__.py` | Module exports |

### Audio Processing (`src/audio/`)
| File | Description |
|------|-------------|
| `extractor.py` | FFmpeg-based audio extraction from video |
| `preprocessor.py` | Noise reduction and normalization |
| `metadata.py` | Audio metadata capture |
| `__init__.py` | Module exports |

### Transcription (`src/transcription/`)
| File | Description |
|------|-------------|
| `transcriber.py` | Faster-Whisper transcription |
| `diarizer.py` | Pyannote.audio speaker diarization |
| `aligner.py` | Word-level timestamp alignment |
| `__init__.py` | Module exports |

### Classification (`src/classification/`)
| File | Description |
|------|-------------|
| `classifier.py` | Content classification (process steps, decisions, etc.) |
| `entity_extractor.py` | spaCy-based entity extraction |
| `__init__.py` | Module exports |

### Extraction (`src/extraction/`)
| File | Description |
|------|-------------|
| `schemas.py` | Pydantic models for PDD structure |
| `pdd_extractor.py` | Structured PDD data extraction |
| `__init__.py` | Module exports |

### Flowchart (`src/flowchart/`)
| File | Description |
|------|-------------|
| `mermaid_generator.py` | Mermaid diagram generation |
| `renderer.py` | PNG/SVG rendering with Mermaid CLI |
| `__init__.py` | Module exports |

### Cataloging (`src/cataloging/`)
| File | Description |
|------|-------------|
| `application_catalog.py` | Application inventory with deduplication |
| `io_catalog.py` | Input/Output cataloging |
| `__init__.py` | Module exports |

### Exceptions (`src/exceptions/`)
| File | Description |
|------|-------------|
| `exception_handler.py` | Exception documentation catalog |
| `business_rules.py` | Business rules extraction |
| `__init__.py` | Module exports |

### Frames (`src/frames/`)
| File | Description |
|------|-------------|
| `frame_extractor.py` | Screenshot extraction with OpenCV |
| `quality_checker.py` | Blur/quality detection |
| `scene_detector.py` | Scene change detection |
| `__init__.py` | Module exports |

### Assembly (`src/assembly/`)
| File | Description |
|------|-------------|
| `document_builder.py` | Word document assembly with python-docx |
| `template_engine.py` | Jinja2 template processing |
| `image_handler.py` | Image embedding and optimization |
| `__init__.py` | Module exports |

### Validation (`src/validation/`)
| File | Description |
|------|-------------|
| `validator.py` | Completeness & consistency validation |
| `quality_scorer.py` | Semantic quality scoring |
| `report_generator.py` | Validation report generation |
| `__init__.py` | Module exports |

### Main Orchestration
| File | Description |
|------|-------------|
| `main.py` | Main orchestrator with 8-step pipeline |
| `__main__.py` | Module entry point |

### Docker & Deployment
| File | Description |
|------|-------------|
| `Dockerfile` | Multi-stage Docker build |
| `docker-compose.yml` | Container orchestration |
| `Makefile` | Task automation |

### Tests (`tests/`)
| File | Description |
|------|-------------|
| `test_audio.py` | Audio processing tests |
| `test_transcription.py` | Transcription tests |
| `test_extraction.py` | PDD extraction tests |
| `__init__.py` | Test module |

### Resources (`resources/`)
| File | Description |
|------|-------------|
| `application_synonyms.yaml` | Application name normalization |
| `business_terms.yaml` | Domain-specific terminology |
| `exception_templates.yaml` | Common exception patterns |

### Documentation
| File | Description |
|------|-------------|
| `README.md` | Project documentation |
| `PROJECT_SUMMARY.md` | This file |

## Processing Pipeline (8 Steps)

1. **Audio Extraction** - Extract audio from video using FFmpeg
2. **Audio Preprocessing** - Noise reduction and normalization
3. **Transcription** - Speech-to-text with Faster-Whisper
4. **Speaker Diarization** - Identify speakers with Pyannote.audio
5. **Content Classification** - Classify segments (process/decision/exception/etc.)
6. **PDD Extraction** - Extract structured process data
7. **Frame Extraction** - Capture screenshots at key timestamps
8. **Document Assembly** - Generate Word document

## LLM Fallback Chain

```
Azure OpenAI (GPT-4) → Google Gemini 1.5 Flash
```

Automatic fallback when:
- Primary LLM fails
- Rate limit hit
- Timeout occurs

## Key Features

- **Modular Architecture**: Each component is independent and testable
- **Type Safety**: Full type hints throughout
- **Error Handling**: Comprehensive exception hierarchy
- **Logging**: Rich console output with progress tracking
- **Configuration**: Environment-based with Pydantic validation
- **Docker Support**: Multi-stage build for production
- **Validation**: Quality scoring and validation reports

## Usage Examples

### Single Video
```bash
python main.py meeting.mp4 -o output/pdd.docx
```

### Batch Processing
```bash
python main.py videos/ -o output/
```

### Docker
```bash
docker-compose up
```

### Python API
```python
from main import MeetingToPDDAgent

agent = MeetingToPDDAgent()
result = agent.process("meeting.mp4", metadata={"title": "Invoice Process"})
```

## Statistics

- **Total Files**: 55+
- **Python Modules**: 40+
- **Lines of Code**: ~5000+
- **Test Files**: 3
- **Resource Files**: 3

## Technology Stack

- **Python 3.10+**
- **FFmpeg + PyDub** (audio)
- **Faster-Whisper** (transcription)
- **Pyannote.audio** (diarization)
- **Azure OpenAI + Gemini** (LLM)
- **spaCy** (NLP)
- **python-docx** (document assembly)
- **Mermaid CLI** (flowcharts)
- **OpenCV** (frame extraction)
