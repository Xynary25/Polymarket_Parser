from setuptools import setup, find_packages

setup(
    name="polymarket_pump_tracker",
    version="1.0.0",
    description="Отслеживание пампов на Polymarket с уведомлениями в Telegram",
    author="Bogdan",
    packages=find_packages(),
    include_package_data=True,
    install_requires=[
        "httpx==0.27.2",
        "python-telegram-bot==21.4",
        "fake-useragent==1.5.1",
        "Pillow==10.3.0",
        "tenacity==9.0.0",
        "pydantic==2.8.2",
        "python-dateutil==2.9.0.post0",
        "python-dotenv==1.0.1",
        "APScheduler==3.10.4",
        "sqlalchemy==2.0.29"
    ],
    extras_require={
        'windows': ['pywin32==306'],
        'build': ['pyinstaller==6.6.0']
    },
    entry_points={
        'console_scripts': [
            'pump-tracker=main:main',
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3.8",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires='>=3.8',
)