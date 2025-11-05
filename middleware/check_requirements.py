import pkg_resources
import subprocess
from pkg_resources import parse_requirements
from pkg_resources import parse_version

def get_installed_packages():
    return {pkg.key: pkg.version for pkg in pkg_resources.working_set}

def read_requirements(file_path):
    with open(file_path) as f:
        requirements = {}
        for req in parse_requirements(f):
            # Remove any version specifiers to get just the package name
            package_name = req.key
            # Get the version specifier if it exists
            version_spec = str(req.specifier) if req.specifier else "Any version"
            requirements[package_name] = version_spec
        return requirements

def main():
    print("Checking installed packages against requirements.txt...\n")
    
    # Get currently installed packages
    installed = get_installed_packages()
    
    # Read requirements.txt
    required = read_requirements('requirements.txt')
    
    print("Status of required packages:")
    print("-" * 60)
    all_installed = True
    
    for package, version_spec in required.items():
        if package in installed:
            print(f"✓ {package:<20} Required: {version_spec:<15} Installed: {installed[package]}")
        else:
            print(f"✗ {package:<20} Required: {version_spec:<15} Not installed")
            all_installed = False
    
    print("\nAdditional Checks:")
    print("-" * 60)
    
    # Check for NLTK data
    import nltk
    nltk_resources = ['punkt', 'stopwords', 'averaged_perceptron_tagger', 
                      'universal_tagset', 'maxent_ne_chunker', 'words']
    
    print("\nNLTK Resources:")
    for resource in nltk_resources:
        try:
            nltk.data.find(f'tokenizers/{resource}' if resource == 'punkt' 
                          else f'corpora/{resource}' if resource in ['stopwords', 'words']
                          else f'taggers/{resource}' if resource == 'averaged_perceptron_tagger'
                          else f'taggers/{resource}' if resource == 'universal_tagset'
                          else f'chunkers/{resource}')
            print(f"✓ {resource:<20} Installed")
        except LookupError:
            print(f"✗ {resource:<20} Not installed")
            all_installed = False
    
    # Check for pdftotext (poppler)
    print("\nSystem Dependencies:")
    try:
        subprocess.run(['pdftotext', '-v'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        print("✓ pdftotext (poppler) Installed")
    except FileNotFoundError:
        print("✗ pdftotext (poppler) Not installed")
        print("  To install poppler:")
        print("  1. Download from: https://github.com/oschwartz10612/poppler-windows/releases/")
        print("  2. Extract to a folder (e.g., C:\\Program Files\\poppler)")
        print("  3. Add bin directory to PATH (e.g., C:\\Program Files\\poppler\\Library\\bin)")
        all_installed = False

    print("\nSummary:")
    print("-" * 60)
    if all_installed:
        print("All requirements are satisfied! ✓")
    else:
        print("Some requirements are missing. Please install missing components.")

if __name__ == "__main__":
    main()