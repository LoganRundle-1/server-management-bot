import paramiko

import os

from dotenv import load_dotenv

load_dotenv()


class VPSClient:
    def __init__(self):
        self.hostname = os.getenv('vps_ip')
        self.username = os.getenv('vps_user')
        self.key_file = os.getenv('vps_key_path')
        self.remote_file = os.getenv('vps_ports_custom')
        self.local_file = "rules.v4"
        self.ssh = None
        self.sftp = None

    def connect(self):
        try:
            key = paramiko.RSAKey.from_private_key_file(self.key_file)
            self.ssh = paramiko.SSHClient()
            self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.ssh.connect(self.hostname, username=self.username, pkey=key)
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

    def download_file(self):
        try:
            self.sftp.get(self.remote_file, self.local_file)
            print(f"Downloaded {self.remote_file} to {self.local_file}")
        except Exception as e:
            print(f"Download failed: {e}")

    def upload_file(self):
        try:
            tmp_remote = "/tmp/rules.v4"
            self.sftp.put(self.local_file, tmp_remote)
            print(f"Uploaded {self.local_file} to {tmp_remote}")

            # Move the file to the actual location with sudo
            move_cmd = f"sudo mv {tmp_remote} {self.remote_file}"
            self.run_command(move_cmd)
            #print(f"Moved {tmp_remote} to {self.remote_file} with sudo")

        except Exception as e:
            print(f"Upload failed: {e}")


    def update_file(self, port, type):
        new_line = f"-A INPUT -p {type} -m state --state NEW -m {type} --dport {port} -j ACCEPT\n"
        try:
            with open(self.local_file, "r") as f:
                lines = f.readlines()

            if type == "tcp":
                for i, line in enumerate(lines):
                    if "#tcp ports" in line:
                        lines.insert(i + 1, new_line)
                        break
            elif type == "udp":
                for i, line in enumerate(lines):
                    if "#udp ports" in line:
                        lines.insert(i + 1, new_line)
                        break

            with open(self.local_file, "w") as f:
                f.writelines(lines)

            #print("Line added successfully!")
        except Exception as e:
            print(f"Failed to update file: {e}")

    def delete_line(self, port, type):
        line_to_delete = f"-A INPUT -p {type} -m state --state NEW -m {type} --dport {port} -j ACCEPT\n"
        try:
            with open(self.local_file, "r") as f:
                lines = f.readlines()

            lines = [line for line in lines if line != line_to_delete]

            with open(self.local_file, "w") as f:
                f.writelines(lines)

            print("Line deleted successfully!")
        except Exception as e:
            print(f"Failed to delete line: {e}")

    def run_command(self, command):
        """Run a command on the VPS and return its output."""
        try:
            stdin, stdout, stderr = self.ssh.exec_command(command)
            output = stdout.read().decode()
            error = stderr.read().decode()
            if error:
                print(f"Command error: {error}")
            return output.strip()
        except Exception as e:
            print(f"Failed to run command: {e}")
            return None

    def open_port(self, port, type):
        self.download_file()
        self.update_file(port, type)
        self.upload_file()
        # Example: reload iptables after updating
        self.run_command("sudo iptables-restore < /etc/iptables/rules.v4")

    def remove_port(self, port, type):
        self.download_file()
        self.delete_line(port, type)
        self.upload_file()
        # Example: reload iptables after updating
        self.run_command("sudo iptables-restore < /etc/iptables/rules.v4")
        #print("Reloaded iptables")

def vps_open_port(port, type):
    client = VPSClient()
    try:
        client.connect()
        client.open_port(port, type)
        return True
    except Exception as e:
        print(f"Error opening port: {e}")
        return False
    finally:
        client.close()

def vps_close_port(port, type):
    client = VPSClient()
    try:
        client.connect()
        client.remove_port(port, type)
        return True
    except Exception as e:
        print(f"Error closing port: {e}")
        return False
    finally:
        client.close()

def reload_iptables():

    client = VPSClient()
    try:
        client.connect()
        client.run_command("sudo iptables-restore < /etc/iptables/rules.v4")
        #print("Reloaded iptables rules.v4")
        return True
    except Exception as e:
        print(f"Error reloading iptables: {e}")
        return False
    finally:
        client.close()
