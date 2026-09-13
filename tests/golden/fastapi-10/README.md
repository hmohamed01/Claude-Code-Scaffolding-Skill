# fastapi-10

Project description

## Getting Started

### Prerequisites

- Python 3.14+

### Installation

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Unix
# .venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
```

### Development

```bash
# Run development server
uvicorn app.main:app --reload  # FastAPI
# python manage.py runserver  # Django
```

### Testing

```bash
pytest
```

## License

MIT
