from setuptools import setup, find_packages

setup(
    name="plsql-to-databricks-accelerator",
    version="1.0.0",
    description="Oracle PL/SQL to Databricks conversion accelerator",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "sqlglot>=25.0.0",
    ],
    extras_require={
        "web": [
            "flask>=3.0",
        ],
        "dev": [
            "pytest>=7.0",
            "pytest-cov",
        ],
    },
)
