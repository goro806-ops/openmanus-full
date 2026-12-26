from setuptools import setup, find_packages

setup(
    name="openmanus",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "pydantic>=2.0",
        "openai",
        # add more as needed
    ],
    entry_points={
        "console_scripts": [
            "openmanus=main:main",
        ],
    },
)
