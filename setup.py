"""
Setup configuration for Adversarial Robustness Probe (adv_probe)
"""
from setuptools import setup, find_packages
from pathlib import Path

# Read the contents of README file
readme_path = Path(__file__).parent / "README.md"
long_description = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""

# Read requirements
requirements_path = Path(__file__).parent / "requirements.txt"
if requirements_path.exists():
    with open(requirements_path, "r", encoding="utf-8") as f:
        requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]
else:
    requirements = [
        "torch>=2.0.0",
        "torchvision>=0.15.0",
        "transformers>=4.30.0",
        "nltk>=3.8",
        "numpy>=1.24.0",
        "matplotlib>=3.7.0",
        "Pillow>=10.0.0",
    ]

setup(
    name="adv_probe",
    version="1.0.0",
    author="AdversarialRobustnessProbe Team",
    author_email="contact@advprobe.dev",
    description="Production-grade tool for stress-testing ML models against adversarial inputs",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/AdversarialRobustnessProbe",
    packages=find_packages(include=["src", "src.*"]),
    package_data={
        "src": ["failure_taxonomy.json"],
    },
    include_package_data=True,
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "adv_probe=src.cli:main",
        ],
    },
    keywords="adversarial robustness machine-learning nlp computer-vision testing",
    project_urls={
        "Bug Reports": "https://github.com/yourusername/AdversarialRobustnessProbe/issues",
        "Source": "https://github.com/yourusername/AdversarialRobustnessProbe",
        "Documentation": "https://github.com/yourusername/AdversarialRobustnessProbe/blob/main/README.md",
    },
)
