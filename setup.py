from setuptools import setup, find_packages

setup(
    name="dlc-mirror",
    version="0.1.0",
    packages=find_packages(exclude=["tests", "tests.*"]),
    install_requires=[
        "opencv-python>=4.5",
        "pandas>=1.5.0,<3.0",
        "openpyxl>=3.0.10",
    ],
    python_requires=">=3.10",
)
