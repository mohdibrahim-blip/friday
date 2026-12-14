from friday.core.router import Router
from unittest.mock import MagicMock

# Mock skill_manager and brain
skill_manager = MagicMock()
skill_manager.list_skills.return_value = ['calculator', 'time_local', 'date_local', 'weather', 'currency', 'converter', 'web', 'app', 'browser', 'brain']
skill_manager.has_skill.return_value = True

brain = MagicMock()

router = Router(skill_manager, brain)

# Also need to mock the classifier's classify method to return "brain" for fallback cases
router.classifier.classify = MagicMock(return_value="brain")

test_cases = [
    ('open youtube', 'browser'),
    ('go to youtube', 'browser'),
    ('go to sleep', 'brain'),  # NOT browser
    ('go to bed', 'brain'),    # NOT browser
    ('um', 'brain'),
    ('tell me a joke', 'brain'),
    ('what time is it', 'time_local'),
    ('open notepad', 'app'),
    ('search for python tutorials', 'web'),  # or brain if ambiguous
    ('what is 2 plus 2', 'calculator'),
    ('go to google.com', 'browser'),
    ('go to reddit', 'browser'),
    ('go to the store', 'brain'),  # NOT browser
    ('go to school', 'brain'),     # NOT browser
]

print('Testing router routes:')
for prompt, expected in test_cases:
    route = router.route(prompt)
    status = 'PASS' if route == expected else 'FAIL'
    print(f'  {status} "{prompt}" -> {route} (expected: {expected})')