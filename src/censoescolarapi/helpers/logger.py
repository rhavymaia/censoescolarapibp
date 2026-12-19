import logging
from logging import StreamHandler
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("censoescolarapi")

logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

# 2 Handlers
# Terminal
streamHandler = StreamHandler()
streamHandler.setFormatter(formatter)
logger.addHandler(streamHandler)

# Arquivo - Rotação automática.
fileHandler = RotatingFileHandler('app.log', maxBytes=10000, backupCount=3)
fileHandler.setFormatter(formatter)
logger.addHandler(fileHandler)
