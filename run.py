import os

from pulse import create_app
from pulse.config import config_by_name

config_class = config_by_name[os.environ.get("FLASK_ENV", "production")]

app = create_app(config_class)

if __name__ == "__main__":    
    app.run(debug=True)