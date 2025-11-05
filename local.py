#local.py

import os
import docker
import psutil
import paramiko
import asyncio
import requests

from dotenv import load_dotenv

load_dotenv()

"""
PORT COMMANDS
"""
def local_open_port(port, type, name):
    try:
        
        file = os.getenv('frpc_path')
        #append mode
        frp = open(file, 'a')
        frp.write(f"\n\n# {name} {port} {type}\n[proxies.{name}]\nname = \"{name}\"\ntype = \"{type}\"\nlocal_ip = \"127.0.0.1\"\nlocal_port = {port}\nremote_port = {port}")
        #print(f"\n\n# {name} {port} {type}\n[proxies.{name}]\n name = \"{name}\"\n type = \"{type}\"\n local_ip = \"127.0.0.1\"\n local_port = {port}\n remote_port = {port}")

        frp.close()
        return True
    except Exception as e:
        print(f"An error had occured while try to open local port: {e}")
        return False
    
def local_close_port(port, type, name):
    try:
        #path to the file from .env
        
        file = os.getenv('frpc_path')
        #read the file
        frp = open(file, 'r')
        lines = frp.readlines()
        frp.close()

        #find the line with the port and delete the 6 lines after it
        for i in range(len(lines)):
            if f"# {name} {port} {type}" in lines[i]:
                del lines[i:i+7]
                break

        #write the file
        frp = open(file, 'w')
        frp.writelines(lines)
        frp.close()
        return True
    except Exception as e:
        print(f"An error had occured while try to close local port: {e}")
        return False
    
def print_ports():
    try:
        file = os.getenv('frpc_path')
        frp = open(file, 'r')
        lines = frp.readlines()
        frp.close()
        oepn_ports = []
        for i in range(len(lines)):
            if "# " in lines[i]:
                oepn_ports.append(lines[i].strip().replace("#", "\\#"))
        return "\n".join(oepn_ports)

    except Exception as e:
        print(f"An error had occured while try to print local ports: {e}")
        return False
    

"""
DOCKER COMMANDS
"""    
def List_Docker_Containers():
    try:
        # Get running containers
        running_output = os.popen('docker ps --format "{{.Names}}: {{.ID}}"').read().strip()
        running_containers = running_output.split('\n') if running_output else []

        # Get offline containers (all - running)
        offline_output = os.popen('docker ps -a --filter "status=exited" --format "{{.Names}}: {{.ID}}"').read().strip()
        offline_containers = offline_output.split('\n') if offline_output else []

        # Combine in a dictionary
        containers = {
            "running": running_containers,
            "offline": offline_containers
        }

        return containers

    except Exception as e:
        print(f"An error had occurred while trying to list docker containers: {e}")
        return False

def Stop_Docker_Container(container_id):
    try:
        os.system(f'docker stop {container_id}')
        return True
    except Exception as e:
        print(f"An error had occured while try to stop docker container: {e}")
        return False
    
def Start_Docker_Container(container_id):
    try:
        os.system(f'docker start {container_id}')
        return True
    except Exception as e:
        print(f"An error had occured while try to start docker container: {e}")
        return False

def Restart_frpc():
    try:
        # Check Docker access
        if os.system('docker info > /dev/null 2>&1') != 0:
            print("Docker is not accessible.")
            return False

        # Get container IDs of frpc containers
        container_ids = os.popen('docker ps --filter "name=frpc" --format "{{.ID}}"').read().strip().split('\n')
        if not container_ids or container_ids == ['']:
            print("No 'frpc' containers found.")
            return False

        # Restart containers one by one (because os.system can't pass list easily)
        success = True
        for cid in container_ids:
            if os.system(f'docker restart {cid} > /dev/null 2>&1') != 0:
                print(f"Failed to restart container {cid}")
                success = False

        if success:
            print("frpc container(s) restarted successfully.")
        return success

    except Exception as e:
        print(f"An error occurred: {e}")
        return False

def purge_old_docker_images():

    try:
        client = docker.from_env()

        # Run prune and capture result
        result = client.images.prune(filters={"dangling": False})

        # result = {'ImagesDeleted': [...], 'SpaceReclaimed': 12345678}
        images_deleted = result.get('ImagesDeleted', [])
        space_reclaimed = result.get('SpaceReclaimed', 0)

        # Convert bytes to MB
        space_reclaimed_mb = round(space_reclaimed / (1024 * 1024), 2)

        return {
            "success": True,
            "deleted_count": len(images_deleted),
            "space_reclaimed_mb": space_reclaimed_mb
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }



    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        mem_used_mb = mem.used // (1024 * 1024)
        mem_total_mb = mem.total // (1024 * 1024)

        # Get CPU temperature from available sensors
        temps = psutil.sensors_temperatures()
        cpu_temp = None

        # Try to find a suitable CPU temperature sensor
        for name, entries in temps.items():
            for entry in entries:
                if 'core' in name.lower() or 'cpu' in name.lower():
                    cpu_temp = entry.current
                    break
            if cpu_temp is not None:
                break

        temp_info = f"CPU Temp: {cpu_temp}°C" if cpu_temp is not None else "CPU Temp: N/A"

        return (
            f"CPU Usage: {cpu_percent}%\n"
            f"Memory Usage: {round((mem_used_mb / mem_total_mb) * 100)}% "
            f"({mem_used_mb} MB used / {mem_total_mb} MB total)\n"
            f"{temp_info}"
        )
    except Exception as e:
        return f"Error fetching system usage: {e}"


   
"""
SSH CONNECT TO SEVER
"""    
class ServerClient:
    def __init__(self):
        self.hostname = os.getenv('server_ip')
        self.username = os.getenv('server_user')
        self.key_filename = os.getenv('server_key_path') 
        self.ssh = None
        self.sftp = None

    def connect(self):
        try:
            self.ssh = paramiko.SSHClient()
            self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.ssh.connect(
                self.hostname,
                username=self.username,
                key_filename=self.key_filename, 
                timeout=10
            )
            self.sftp = self.ssh.open_sftp()
            print(f"Connected to {self.hostname}")
        except Exception as e:
            print(f"Connection failed: {e}")
            raise e
    def close(self):
        if self.sftp:
            self.sftp.close()
        if self.ssh:
            self.ssh.close()
        print("Connection closed.")

"""
SYSTEM COMMANDS
"""
def system_usage():
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        mem_used_mb = mem.used // (1024 * 1024)
        mem_total_mb = mem.total // (1024 * 1024)

        # Get CPU temperature from available sensors
        temps = psutil.sensors_temperatures()
        cpu_temp = None

        # Try to find a suitable CPU temperature sensor
        for name, entries in temps.items():
            for entry in entries:
                if 'core' in name.lower() or 'cpu' in name.lower():
                    cpu_temp = entry.current
                    break
            if cpu_temp is not None:
                break

        temp_info = f"CPU Temp: {cpu_temp}°C" if cpu_temp is not None else "CPU Temp: N/A"

        return (
            f"CPU Usage: {cpu_percent}%\n"
            f"Memory Usage: {round((mem_used_mb / mem_total_mb) * 100)}% "
            f"({mem_used_mb} MB used / {mem_total_mb} MB total)\n"
            f"{temp_info}"
        )
    except Exception as e:
        return f"Error fetching system usage: {e}"

async def run_command_async(command, use_sudo=False):
    def run_blocking():
        client = ServerClient()
        client.connect()

        try:
            if use_sudo:
                sudo_password = os.getenv('SUDO_PASSWORD')
                if not sudo_password:
                    raise Exception("SUDO_PASSWORD not set in environment.")

                final_command = f"sudo -S {command}"
                stdin, stdout, stderr = client.ssh.exec_command(final_command, get_pty=True)
                stdin.write(sudo_password + "\n")
                stdin.flush()
            else:
                stdin, stdout, stderr = client.ssh.exec_command(command)

            output = stdout.read().decode()

            if use_sudo:
                lines = output.split('\n')
                if len(lines) > 2:
                    output = '\n'.join(lines[2:])
                else:
                    output = ''

            error = stderr.read().decode()

            if error.strip():
                return f"Error: {error.strip()}"
            return output.strip()

        except Exception as e:
            return f"Exception occurred: {e}"
        finally:
            client.close()

    return await asyncio.to_thread(run_blocking)


"""
SCRIPT Class
"""
class Scripts(ServerClient):
    def __init__(self):
        super().__init__()
        self.scripts_path = os.getenv('scripts_path')

    async def run_script(self, script_name, use_sudo=False):
        script_path = os.path.join(self.scripts_path, script_name)
        command = f"bash {script_path}"
        return await run_command_async(command, use_sudo=use_sudo)
    
    async def list_scripts(self):
        command = f"ls {self.scripts_path}"
        return await run_command_async(command)
    
    async def update_scripts(self):
        command = f"sudo chmod +x {self.scripts_path}/*.sh"
        return await run_command_async(command)
    
    async def delete_script(self, script_name):
        script_path = os.path.join(self.scripts_path, script_name)
        command = f"rm {script_path}"
        return await run_command_async(command)
    
    async def create_script(self, script_name, script_content):
        script_path = os.path.join(self.scripts_path, script_name)
        
        self.connect()  
        try:
            sftp = self.ssh.open_sftp()

            await run_command_async(f"mkdir -p {self.scripts_path}")

            with sftp.file(script_path, 'w') as remote_file:
                for line in script_content.split('\\n'):
                    remote_file.write(line + '\n')
            
            sftp.close()

            command = f"chmod +x {script_path}"
            output = await run_command_async(command)

            return output
        finally:
            self.close()

"""
SCRIPT COMMANDS
"""    
async def refresh_scripts():
    scripts = Scripts()
    return await scripts.update_scripts()

async def run_script(script_name, use_sudo=False):
    scripts = Scripts()
    return await scripts.run_script(script_name, use_sudo=use_sudo)

async def list_scripts():

    scripts = Scripts()
    return await scripts.list_scripts()

async def delete_script(script_name):
    scripts = Scripts()
    return await scripts.delete_script(script_name)

async def create_script(script_name, script_content):
    scripts = Scripts()
    return await scripts.create_script(script_name, script_content)
