import subprocess
import sys
import shutil

def run_command(cmd, check=True):
    try:
        result = subprocess.run(cmd, shell=True, check=check, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return True, result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return False, e.stderr.strip()

def check_docker_installed():
    print("Checking Docker installation...")
    if not shutil.which("docker"):
        print("❌ Docker is not installed or not in PATH.")
        return False
    
    success, output = run_command("docker --version")
    if success:
        print(f"✅ Docker is installed: {output}")
        return True
    else:
        print(f"❌ Docker check failed: {output}")
        return False

def check_docker_permission():
    print("Checking Docker permissions...")
    success, output = run_command("docker ps")
    if success:
        print("✅ Current user has Docker permissions.")
        return True
    else:
        print(f"❌ Permission denied. Output: {output}")
        print("👉 Tip: Run 'sudo usermod -aG docker $USER' and restart your session.")
        return False

def check_and_pull_image(image_name):
    print(f"Checking for image: {image_name}...")
    success, output = run_command(f"docker images -q {image_name}")
    
    if success and output:
        print(f"✅ Image {image_name} is already available.")
        return True
    
    print(f"⚠️ Image {image_name} not found. Attempting to pull...")
    success, output = run_command(f"docker pull {image_name}")
    if success:
        print(f"✅ Successfully pulled {image_name}.")
        return True
    else:
        print(f"❌ Failed to pull image {image_name}: {output}")
        return False

def main():
    print("=== OpenClaw Environment Check ===\n")
    
    if not check_docker_installed():
        sys.exit(1)
        
    if not check_docker_permission():
        sys.exit(1)
        
    if not check_and_pull_image("node:20-slim"):
        sys.exit(1)
        
    print("\n✅ All checks passed! The environment is ready for Dockerized Agents.")

if __name__ == "__main__":
    main()
