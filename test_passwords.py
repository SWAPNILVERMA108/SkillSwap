import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'skillswap.settings')
django.setup()
from accounts.forms import SignupForm

passwords = [
    'abcd1234',
    'password1',
    'test1234',
    'aman1234',
    'Aman1234',
    'skillswap1',
    'Pass1234',
    'MyG00dPwd',
    'Secure99!',
    'HelloWorld1',
]

for pwd in passwords:
    form = SignupForm(data={
        'email': 'test_{}@test.com'.format(pwd.lower()),
        'first_name': 'Aman',
        'last_name': 'Test',
        'password1': pwd,
        'password2': pwd,
    })
    if form.is_valid():
        print('Password "{}" -> ACCEPTED'.format(pwd))
    else:
        print('Password "{}" -> REJECTED: {}'.format(pwd, dict(form.errors)))
