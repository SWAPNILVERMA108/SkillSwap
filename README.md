# SkillSwap 🎓

> A skill-exchange platform for college students where users teach one skill and learn another.

![SkillSwap Logo](https://img.shields.io/badge/SkillSwap-Teal?style=for-the-badge&logo=skillshare)
![Django](https://img.shields.io/badge/Django-5.0-092E20?style=flat&logo=django)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?style=flat&logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=flat&logo=redis)
![Celery](https://img.shields.io/badge/Celery-5-37814A?style=flat&logo=celery)
![Django REST Framework](https://img.shields.io/badge/DRF-3.15-092E20?style=flat&logo=django)
![WebSocket](https://img.shields.io/badge/WebSocket-Channels-092E20?style=flat)

## 📸 Screenshots

> Screenshots have not been added to the repository yet.

---

## ✨ Features

### 🎯 Core Features
- **Smart Matching Algorithm** - Scores skill exchanges using mutual or partial overlaps, proficiency fit, shared college, and user ratings
- **Skill Management** - Add skills you teach (OFFER) and skills you want to learn (WANT) with proficiency levels
- **Session Scheduling** - Book online/offline sessions with automatic clash detection
- **Real-time Chat** - WebSocket-powered chat between matched users
- **Reviews & Ratings** - 5-star rating system after completed sessions
- **Email Verification** - Secure account registration with email verification
- **Session Reminders** - Automated email reminders 1 hour before sessions

### 🔐 Authentication & Security
- JWT-based API authentication (djangorestframework-simplejwt)
- Email as login field (custom User model)
- Rate limiting on auth and match endpoints
- CSRF protection, input validation
- User blocking/reporting system
- Environment-based configuration (python-decouple)

### 📱 User Experience
- Clean Bootstrap 5 UI with responsive design
- Dashboard with match suggestions, upcoming sessions, unread messages
- Public profiles showing skills, ratings, and reviews
- Search and filter users by skill, category, rating
- Session lifecycle: Propose → Confirm → Reschedule/Cancel → Complete → Review

### 🛠 Technical Features
- **6 Django Apps**: accounts, skills, matching, sessions_app, reviews, chat
- **REST API** with pagination, filtering, permissions
- **Async Tasks**: Celery + Redis for matching, reminders, cleanup
- **Real-time**: Django Channels + Redis for chat
- **Admin Panel**: Customized for managing users, skills, matches, reports
- **Testing**: Pytest suite covering matching, sessions, permissions, models, and reviews

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- PostgreSQL 15+ (or SQLite for development)
- Redis 7+

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd SkillSwap
```

2. **Create virtual environment**
```bash
python -m venv venv
# macOS/Linux
source venv/bin/activate
# Windows Command Prompt
venv\Scripts\activate.bat
# Windows PowerShell
venv\Scripts\Activate.ps1
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env  # macOS/Linux
# On Windows Command Prompt: copy .env.example .env
# On Windows PowerShell: Copy-Item .env.example .env
# Edit .env with your settings
```

5. **Set up database**
```bash
# For SQLite (development)
python manage.py migrate

# For PostgreSQL (production)
# Ensure PostgreSQL is running and configured in .env
python manage.py migrate
```

6. **Create superuser**
```bash
python manage.py createsuperuser
```

7. **Collect static files**
```bash
python manage.py collectstatic
```

8. **Run development server**
```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/` 🎉

---

## 🔧 Development Setup

### Running All Services

**Terminal 1 - Django Server**
```bash
python manage.py runserver
```

**Terminal 2 - Redis** (required for Celery & Channels)
```bash
redis-server
```

**Terminal 3 - Celery Worker**
```bash
celery -A skillswap worker -l info
```

**Terminal 4 - Celery Beat** (for scheduled tasks)
```bash
celery -A skillswap beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

**Terminal 5 - Daphne** (for WebSocket support)
```bash
daphne -b 0.0.0.0 -p 8001 skillswap.asgi:application
```

### Running Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_matching.py -v
```

### Creating Sample Data
```bash
python manage.py shell -c "
from accounts.models import User
from skills.models import Skill, UserSkill, SkillType, ProficiencyLevel, SkillCategory

# Create skills
python_skill = Skill.objects.create(name='Python', category=SkillCategory.PROGRAMMING)
guitar = Skill.objects.create(name='Guitar', category=SkillCategory.MUSIC)
spanish = Skill.objects.create(name='Spanish', category=SkillCategory.LANGUAGE)

# Create users
u1 = User.objects.create_user(email='alice@example.com', username='alice', password='pass123', first_name='Alice', college='MIT')
u2 = User.objects.create_user(email='bob@example.com', username='bob', password='pass123', first_name='Bob', college='MIT')

# Add skills
UserSkill.objects.create(user=u1, skill=python_skill, type=SkillType.OFFER, proficiency=ProficiencyLevel.EXPERT)
UserSkill.objects.create(user=u1, skill=guitar, type=SkillType.WANT)
UserSkill.objects.create(user=u2, skill=guitar, type=SkillType.OFFER, proficiency=ProficiencyLevel.INTERMEDIATE)
UserSkill.objects.create(user=u2, skill=python_skill, type=SkillType.WANT)
"
```

---

## 📁 Project Structure

```
SkillSwap/
├── accounts/           # User authentication & profiles
│   ├── models.py       # Custom User model
│   ├── views.py        # Auth, profile, dashboard, search
│   ├── api_views.py    # DRF ViewSets
│   └── serializers.py  # DRF Serializers
├── skills/             # Skill management
│   ├── models.py       # Skill, UserSkill
│   ├── views.py        # Skill CRUD
│   └── api_views.py    # DRF ViewSets
├── matching/           # Match algorithm & logic
│   ├── models.py       # Match model
│   ├── utils.py        # Scoring algorithm
│   ├── tasks.py        # Celery tasks
│   └── api_views.py    # DRF ViewSets
├── sessions_app/       # Session scheduling
│   ├── models.py       # SwapSession
│   ├── views.py        # Session CRUD + actions
│   ├── tasks.py        # Reminder emails
│   └── api_views.py    # DRF ViewSets
├── reviews/            # Reviews & ratings
│   ├── models.py       # Review model
│   ├── views.py        # Review CRUD
│   └── api_views.py    # DRF ViewSets
├── chat/               # Real-time chat
│   ├── models.py       # Message model
│   ├── consumers.py    # WebSocket consumer
│   ├── routing.py      # WebSocket routes
│   └── views.py        # Chat list & room
├── skillswap/          # Project settings
│   ├── settings.py     # Main settings
│   ├── urls.py         # Root URLs
│   ├── asgi.py         # ASGI for Channels
│   ├── celery.py       # Celery config
│   └── signals.py      # Django signals
├── templates/          # Django templates
├── static/             # Static files (CSS, JS)
├── media/              # User uploads
├── tests/              # Pytest tests
│   ├── conftest.py     # Fixtures
│   ├── test_matching.py
│   ├── test_sessions.py
│   ├── test_permissions.py
│   └── test_models.py
├── manage.py
├── requirements.txt
├── pytest.ini
├── .env.example
├── DEPLOYMENT.md
└── README.md
```

---

## 🔌 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Register new user |
| POST | `/api/auth/login/` | Get JWT tokens |
| POST | `/api/auth/refresh/` | Refresh access token |
| POST | `/api/auth/verify/` | Verify token |

### Skills
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/skills/` | List all skills (paginated, filterable) |
| GET | `/api/skills/categories/` | Skills grouped by category |
| GET | `/api/my-skills/` | Current user's skills |
| POST | `/api/my-skills/?type=OFFER` | Add offered skill |
| POST | `/api/my-skills/?type=WANT` | Add wanted skill |
| PATCH | `/api/my-skills/{id}/` | Update skill proficiency/notes |
| DELETE | `/api/my-skills/{id}/` | Remove skill |

### Matches
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/matches/` | List user's matches |
| GET | `/api/matches/suggestions/` | Get generated match suggestions |
| GET | `/api/matches/accepted/` | List accepted matches |
| POST | `/api/matches/{user_id}/request_match/` | Request match with a user |
| POST | `/api/matches/{id}/accept/` | Accept match |
| POST | `/api/matches/{id}/decline/` | Decline match |

### Sessions
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/sessions/` | List user's sessions |
| GET | `/api/sessions/upcoming/` | Upcoming sessions |
| GET | `/api/sessions/past/` | Past sessions |
| POST | `/api/sessions/` | Create session proposal |
| POST | `/api/sessions/{id}/confirm/` | Confirm session |
| POST | `/api/sessions/{id}/reschedule/` | Reschedule session |
| POST | `/api/sessions/{id}/cancel/` | Cancel session |
| POST | `/api/sessions/{id}/complete/` | Mark complete |

### Reviews
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/reviews/` | List reviews (given/received) |
| GET | `/api/reviews/pending/` | Sessions ready for review |
| POST | `/api/reviews/` | Create review |
| PATCH | `/api/reviews/{id}/` | Update review |
| DELETE | `/api/reviews/{id}/` | Delete review |

---

## 🧪 Testing

### Test Coverage
- **Matching Algorithm**: Score calculation, mutual/partial matches, exclusions
- **Session Clash Detection**: Teacher/learner conflicts, edge cases
- **Permissions**: API access control, ownership validation
- **Review Rules**: Participant validation, rating bounds, duplicate prevention

### Run Tests
```bash
# All tests
pytest -v

# Specific areas
pytest tests/test_matching.py -v      # Matching algorithm
pytest tests/test_sessions.py -v      # Session clash detection
pytest tests/test_permissions.py -v   # Permissions & reviews
pytest tests/test_models.py -v        # Model validation
```

---

## 🚀 Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed instructions on deploying to:
- **Render** (recommended)
- **Railway**
- **Docker** (any cloud provider)

### Quick Deploy to Render
1. Push the repository, including `render.yaml`, to GitHub
2. In Render, choose **New → Blueprint** and connect the repository
3. Review the services and estimated charges, then apply the Blueprint
4. See [DEPLOYMENT.md](DEPLOYMENT.md) for email setup and post-deployment steps

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Code Style
- Follow PEP 8
- Use type hints where possible
- Write tests for new features
- Update documentation

## 🙏 Acknowledgments

- Django & Django REST Framework teams
- Bootstrap 5 for UI components
- Celery & Redis for async processing
- Django Channels for WebSocket support
- All open-source contributors

---

<div align="center">
  <strong>Built with ❤️ for college students everywhere</strong>
  <br>
  <em>Teach what you know. Learn what you don't.</em>
</div>