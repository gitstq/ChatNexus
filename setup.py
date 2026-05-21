"""
Setup configuration for ChatNexus.

Provides package metadata and installation configuration for pip.
"""

from setuptools import find_packages, setup

# Read long description from README if available
try:
    with open("README.md", "r", encoding="utf-8") as f:
        long_description = f.read()
except FileNotFoundError:
    long_description = "ChatNexus - Lightweight Terminal AI Multi-Model Conversation Manager & Smart Routing Engine"

# Read requirements
try:
    with open("requirements.txt", "r", encoding="utf-8") as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]
except FileNotFoundError:
    requirements = ["httpx>=0.24.0", "rich>=13.0.0"]

setup(
    name="chatnexus",
    version="1.0.0",
    description="Lightweight Terminal AI Multi-Model Conversation Manager & Smart Routing Engine",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="ChatNexus Team",
    python_requires=">=3.8",
    packages=find_packages(),
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "mypy>=1.0.0",
            "flake8>=6.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "chatnexus=chatnexus.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Communications :: Chat",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
)
