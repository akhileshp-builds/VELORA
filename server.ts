import {execSync, spawn, spawnSync} from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const VENV_DIR = '/tmp/djvenv';
const VENV_PYTHON = path.join(VENV_DIR, 'bin', 'python');
const VENV_PIP = path.join(VENV_DIR, 'bin', 'pip');
const PORT = process.env.PORT || '3000';

function ensureDjangoEnvironment(): void {
  if (!fs.existsSync(VENV_PYTHON)) {
    console.log('Bootstrapping Python virtual environment for Django...');
    execSync(`python3 -m venv --without-pip ${VENV_DIR}`, {stdio: 'inherit'});
    execSync(`curl -sS https://bootstrap.pypa.io/get-pip.py | ${VENV_PYTHON}`, {
      stdio: 'inherit',
    });
    execSync(`${VENV_PIP} install --no-cache-dir -r requirements.txt`, {
      stdio: 'inherit',
    });
  }
}

function buildDjangoEnv(): NodeJS.ProcessEnv {
  return {
    ...process.env,
    DJANGO_DEBUG: 'True',
    DJANGO_ALLOWED_HOSTS: '*',
    DJANGO_ALLOW_IFRAME_PREVIEW: 'True',
    DJANGO_CSRF_TRUSTED_ORIGINS:
      'https://*.run.app,http://localhost:3000,http://127.0.0.1:3000',
    PYTHONUNBUFFERED: '1',
  };
}

function prepareDatabase(env: NodeJS.ProcessEnv): void {
  const migrateResult = spawnSync(
    VENV_PYTHON,
    ['manage.py', 'migrate', '--noinput'],
    {stdio: 'inherit', env},
  );
  if (migrateResult.status !== 0) {
    process.exit(migrateResult.status ?? 1);
  }

  // Seed a default local preview administrator account and sample bookings once.
  const seedScript = [
    'from datetime import time, timedelta',
    'from django.contrib.auth import get_user_model',
    'from django.utils import timezone',
    'from reservations.models import Customer, Reservation',
    'User = get_user_model()',
    'if not User.objects.filter(username="admin").exists():',
    '    User.objects.create_superuser("admin", "admin@velora.example", "admin123")',
    'if Reservation.objects.count() == 0:',
    '    today = timezone.localdate()',
    '    samples = [',
    '        ("Clara Bennett", "clara.bennett@example.com", "+1 (503) 555-0144", today + timedelta(days=2), time(19, 0), 4, 3, "Anniversary dinner; quiet corner table requested.", Reservation.Status.CONFIRMED),',
    '        ("Julian Mercer", "julian.mercer@example.com", "+1 (503) 555-0182", today + timedelta(days=2), time(19, 0), 2, None, "One guest is vegetarian.", Reservation.Status.PENDING),',
    '        ("Nadia Okafor", "nadia.okafor@example.com", "+1 (503) 555-0195", today + timedelta(days=3), time(20, 0), 6, 7, "Celebrating a promotion.", Reservation.Status.CONFIRMED),',
    '        ("Thomas Lindqvist", "thomas.l@example.com", "+1 (503) 555-0123", today + timedelta(days=4), time(18, 30), 2, None, "", Reservation.Status.PENDING),',
    '    ]',
    '    for name, email, phone, b_date, b_time, guests, table_no, note, status in samples:',
    '        c = Customer.objects.create(customer_name=name, email=email, phone=phone)',
    '        Reservation.objects.create(customer=c, booking_date=b_date, booking_time=b_time, guests=guests, table_number=table_no, special_request=note, status=status)',
  ].join('\n');

  const seedResult = spawnSync(
    VENV_PYTHON,
    ['manage.py', 'shell', '-c', seedScript],
    {stdio: 'inherit', env},
  );
  if (seedResult.status !== 0) {
    process.exit(seedResult.status ?? 1);
  }
}

ensureDjangoEnvironment();
const djangoEnv = buildDjangoEnv();
prepareDatabase(djangoEnv);

console.log(`Starting Django development server on 0.0.0.0:${PORT}...`);
const child = spawn(
  VENV_PYTHON,
  ['manage.py', 'runserver', `0.0.0.0:${PORT}`, '--noreload'],
  {
    stdio: 'inherit',
    env: djangoEnv,
  },
);

child.on('exit', (code) => {
  process.exit(code ?? 0);
});

process.on('SIGTERM', () => child.kill('SIGTERM'));
process.on('SIGINT', () => child.kill('SIGINT'));
