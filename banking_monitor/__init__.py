"""Banking Transaction Monitor — AML-style monitoring platform (stdlib only)."""
from .api import BankingAPI
from .config import MonitorConfig
from .demo import seed_demo
from .errors import BankingError, ValidationError, NotFoundError
from .models import Customer, Account, Transaction, Alert, Case
from .store import Store
__version__="1.0.0"
__all__=["BankingAPI","MonitorConfig","seed_demo","BankingError","ValidationError",
         "NotFoundError","Customer","Account","Transaction","Alert","Case","Store","__version__"]
