#!/usr/bin/env python3
"""
Text2SQL Evaluation Framework Setup Script
"""

from setuptools import setup, find_packages
import os

# 读取README文件
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "Text2SQL Evaluation Framework"

# 读取requirements文件
def read_requirements():
    requirements_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    if os.path.exists(requirements_path):
        with open(requirements_path, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return []

setup(
    name="text2sql-evaluation-framework",
    version="1.0.0",
    author="Text2SQL Team",
    author_email="team@text2sql.com",
    description="A comprehensive evaluation framework for Text-to-SQL systems",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/text2sql/evaluation-framework",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Database",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=21.0",
            "flake8>=3.8",
            "mypy>=0.800",
        ],
        "web": [
            "flask>=2.0",
            "flask-cors>=3.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "text2sql-eval=text2sql.cli:main",
            "text2sql-automation=scripts.automation.text2sql_automation:main",
        ],
    },
    include_package_data=True,
    package_data={
        "text2sql": ["sql/*.sql", "web/templates/*.html", "web/static/*"],
    },
    zip_safe=False,
    keywords="text2sql, sql, evaluation, nlp, database, ai",
    project_urls={
        "Bug Reports": "https://github.com/text2sql/evaluation-framework/issues",
        "Source": "https://github.com/text2sql/evaluation-framework",
        "Documentation": "https://text2sql-evaluation.readthedocs.io/",
    },
)