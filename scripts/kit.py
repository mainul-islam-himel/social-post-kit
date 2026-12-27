"""Where the user's own converted templates live. Kept outside the skill folder on purpose, so that
purchased designs are never published together with the kit and survive an update of the skill."""
import os
def library(): return os.environ.get('SOCIAL_POST_KIT_LIBRARY') or os.path.join(os.path.expanduser('~'),'.social-post-kit','library').replace('\\','/')
