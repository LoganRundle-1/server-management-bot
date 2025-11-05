import discord
from discord.ext import commands
from discord import app_commands
import os
from vps import vps_open_port, vps_close_port, reload_iptables
from local import *

from dotenv import load_dotenv

load_dotenv()


# Get environment variables
token = os.getenv('token')
server_ip = os.getenv('server_ip')
vps_ip = os.getenv('vps_ip')

intents = discord.Intents.default()
intents.message_content = True


bot = commands.Bot(command_prefix='/', intents=intents, help_command=None)

#notifies when the bot is ready
@bot.event
async def on_ready():
    print(f'{bot.user.name} bot is now ready and online - {bot.user.id}')
    await bot.tree.sync()

#notifies when an error occurs
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        await ctx.send("Command not found. Use /help to see available commands.")
    else:
        await ctx.send(f"An error occurred: {error}")

"""
BOT COMMANDS
"""
#sets up all necsasary files and folders
@bot.tree.command(name="setup", description="Setup the bot")
async def setup_command(interaction: discord.Interaction):
    await interaction.response.defer()
    try:
        print("Setting up the bot...")
        script = "update.sh"
        script_content = '#!/bin/bash\necho "Updating package lists..."\nsudo -S apt update -y > /dev/null 2>&1 && echo "Package lists updated."\necho "Upgrading system packages..."\nsudo -S apt upgrade -y > /dev/null 2>&1 && echo "System packages upgraded."\necho "Performing full upgrade..."\nsudo -S apt full-upgrade -y > /dev/null 2>&1 && echo "Full upgrade done."\necho "Removing unnecessary packages..."\nsudo -S apt autoremove -y > /dev/null 2>&1 && echo "Unnecessary packages removed."\necho "Cleaning up old Docker images..."\nsudo -S docker image prune -af'
        print(f'update.sh not made yet making now')
        await create_script(script, script_content)
        await interaction.followup.send(f"Script '{script}' created successfully.\nRun /update again to update")
        await interaction.followup.send("✅ Bot setup successfully.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

"""
DISCORD COMMANDS
"""
#syncs commands with discord
@bot.tree.command(name="sync", description="Force sync commands")
async def sync_command(interaction: discord.Interaction):
    await bot.tree.sync()
    await interaction.response.send_message("Commands synced!")

# Slash Command for Help
@bot.tree.command(name="help", description="Shows available commands")
async def help_command(interaction: discord.Interaction):
    help_text = (
        "**⚙️ General Commands:**\n"
        "/help - Show this help message\n"
        "/info - Show bot information\n"
        "/ping - Check bot latency\n"
        "/ip - Show server and VPS IP addresses\n"
        "/clearchat [limit] - Clear chat messages (0 or blank for all)\n"
        "/sync - Force sync slash commands with Discord\n"
        "/setup - Setup the bot and create update scripts\n"
        "\n"
        "**🌐 Network Commands:**\n"
        "/openport <name> <port> <type> - Open a port (both VPS and local)\n"
        "/closeport <name> <port> <type> - Close a port (both VPS and local)\n"
        "/refreshports - Refresh and update port list\n"
        "/reload - Reload iptables rules\n"
        "/ports - List all open ports\n"
        "\n"
        "**🐳 Docker Commands:**\n"
        "/frprestart - Restart the FRP container\n"
        "/pruneimages - Clean up old Docker images\n"
        "/listcontainers - Show running and offline containers\n"
        "/stopcontainer <container_id> - Stop a container\n"
        "/startcontainer <container_id> - Start a container\n"
        "\n"
        "**🖥️ System Commands:**\n"
        "/system - Show system stats (CPU, Memory, Temperature)\n"
        "/run <command> - Execute a command on the server\n"
        "\n"
        "**📜 Script Commands:**\n"
        "/scripts - List all available scripts\n"
        "/createscript <name> <content> - Create a new script\n"
        "/deletescript <name> - Remove a script\n"
        "/runscript <name> [sudo] - Execute a script (with optional sudo)\n"
        "/refreshscripts - Update script permissions\n"
        "/update - Run system update script\n"
    )
    await interaction.response.send_message(help_text)

# Slash Command for Info
@bot.tree.command(name="info", description="Shows bot information")
async def info_command(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"Bot Name: {bot.user.name}\nBot ID: {bot.user.id}\nServer IP: {server_ip}\nLatency: {round(bot.latency * 1000)}ms"
    )

# Slash Command for Ping
@bot.tree.command(name="ping", description="Check bot latency")
async def ping_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"Latency is {round(bot.latency * 1000)}ms")

# Slash Command for IPs
@bot.tree.command(name="ip", description="Shows server and VPS IP addresses")
async def ip_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"Server IP: {server_ip}\nVPS IP: {vps_ip}")

# Slash Command for Clearing Chat
@bot.tree.command(name="clearchat", description="Clear chat messages silently")
@app_commands.describe(limit="The number of messages to delete (all is 0)")
async def clearchat_command(interaction: discord.Interaction, limit: int = 0):
    await interaction.response.send_message("Clearing messages...", ephemeral=True)
    if limit == 0:
        await interaction.channel.purge()
    else:
        await interaction.channel.purge(limit=limit)



"""
VPS COMMANDS
"""

# Slash Command to Open Port
@bot.tree.command(name="openport", description="Open a port on VPS and local server")
@app_commands.describe(port="Port number", type="Port type", name="Port name")
async def openport_command(interaction: discord.Interaction, name: str, port: int, type: str = "tcp"):
    banned = [22, 80, 443, 7000, 7500]
    if port in banned:
        await interaction.response.send_message(f"Port {port} is protected and cannot be opened.")
        return
    await interaction.response.send_message(f"Attempting to open port {port} ({type})")

    if vps_open_port(port, type):
        await interaction.followup.send(f"Port vps {port} opened successfully.")
    else:
        await interaction.followup.send(f"Failed to open vps port {port}.")

    if local_open_port(port, type, name):
        await interaction.followup.send(f"Port local {port} opened successfully.")
    else:
        await interaction.followup.send(f"Failed to open local port {port}.")

# Slash Command to Close Port
@bot.tree.command(name="closeport", description="Close a port on VPS and local server")
@app_commands.describe(port="Port number", type="Port type", name="Port name")
async def closeport_command(interaction: discord.Interaction, name: str, port: int, type: str = "tcp"):
    banned = [22, 80, 443, 7000, 7500]
    if port in banned:
        await interaction.response.send_message(f"Port {port} is protected and cannot be closed.")
        return
    await interaction.response.send_message(f"Attempting to close port {port} ({type})")

    if vps_close_port(port, type):
        await interaction.followup.send(f"Port vps {port} closed successfully.")
    else:
        await interaction.followup.send(f"Failed to close vps port {port}.")

    if local_close_port(port, type, name):
        await interaction.followup.send(f"Port local {port} closed successfully.")
    else:
        await interaction.followup.send(f"Failed to close local port {port}.")

@bot.tree.command(name="refreshports", description="Refresh and update port list")
async def refresh_ports_command(interaction: discord.Interaction):
    await interaction.response.defer()
    try:
        #reload iptables
        if reload_iptables():
            await interaction.followup.send(f"iptables reloaded successfully.")
        else:
            await interaction.followup.send(f"Failed to reload iptables.")
        #restart frp
        if Restart_frpc():
            await interaction.followup.send(f"FRP restarted successfully.")
        else:
            await interaction.followup.send(f"Failed to restart FRP.")
        await interaction.followup.send("✅ Ports refreshed successfully.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

# Slash Command to Reload iptables
@bot.tree.command(name="reload", description="Reload iptables on the VPS")
async def reload_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"Reloading iptables")
    if reload_iptables():
        await interaction.followup.send(f"iptables reloaded successfully.")
    else:
        await interaction.followup.send(f"Failed to reload iptables.")

# Slash Command to List Open Ports
@bot.tree.command(name="ports", description="List open ports")
async def ports_command(interaction: discord.Interaction):
    ports = print_ports()
    await interaction.response.send_message(f"Open ports:\n{ports}")



"""
DOCKER COMMANDS
"""

# Slash Command to Restart FRP
@bot.tree.command(name="frprestart", description="Restart FRP")
async def frprestart_command(interaction: discord.Interaction):
    await interaction.response.send_message(f"Restarting FRP")
    if Restart_frpc():
        await interaction.followup.send(f"FRP restarted successfully.")
    else:
        await interaction.followup.send(f"Failed to restart FRP.")

#removes old docker images
@bot.tree.command(name="pruneimages", description="Prune old Docker images and show reclaimed space")
async def prune_images_command(interaction: discord.Interaction):
    await interaction.response.send_message("Pruning old Docker images...")

    from local import purge_old_docker_images  

    result = purge_old_docker_images()

    if result["success"]:
        if result['space_reclaimed_mb'] < 1000:
            reclaimed_str = f"💾 Reclaimed {result['space_reclaimed_mb']} MB of disk space."
        else:
            reclaimed_str = f"💾 Reclaimed {round(result['space_reclaimed_mb'] / 1024, 2)} GB of disk space."
        await interaction.followup.send(
            f"✅ Pruned {result['deleted_count']} images.\n{reclaimed_str}"
        )

    else:
        await interaction.followup.send(
            f"❌ Failed to prune images:\n{result['error']}"
        )

#lists docker containers
@bot.tree.command(name="listcontainers", description="List running and offline Docker containers")
async def list_containers_command(interaction: discord.Interaction):
    await interaction.response.defer()
    try:
        containers = List_Docker_Containers()
        if containers:
            running = containers.get("running", [])
            offline = containers.get("offline", [])

            running_text = "\n".join(running) if running else "No running containers."
            offline_text = "\n".join(offline) if offline else "No offline containers."

            response = (
                "**🟢 Running Containers:**\n"
                f"```\n{running_text}\n```"
                "\n"
                "**⚪ Offline Containers:**\n"
                f"```\n{offline_text}\n```"
            )

            await interaction.followup.send(response)
        else:
            await interaction.followup.send("❌ No containers found.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: `{e}`")
        
@bot.tree.command(name="stopcontainer", description="Stop a running docker container")
@app_commands.describe(container_id="ID of the container to stop")
async def stop_container_command(interaction: discord.Interaction, container_id: str):
    await interaction.response.defer()
    try:
        if Stop_Docker_Container(container_id):
            await interaction.followup.send(f"Container '{container_id}' stopped successfully.")
        else:
            await interaction.followup.send(f"Failed to stop container '{container_id}'.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

@bot.tree.command(name="startcontainer", description="Start a stopped docker container")
@app_commands.describe(container_id="ID of the container to start")
async def start_container_command(interaction: discord.Interaction, container_id: str):
    await interaction.response.defer()
    try:
        if Start_Docker_Container(container_id):
            await interaction.followup.send(f"Container '{container_id}' started successfully.")
        else:
            await interaction.followup.send(f"Failed to start container '{container_id}'.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")


"""
SYSTEM COMMANDS
"""

#shows system usage
@bot.tree.command(name="system", description="Info about system usage")
async def system_usage_command(interaction: discord.Interaction):
    print("Received /system command")
    await interaction.response.defer()
    usage = system_usage()
    print(f"System usage: {usage}")
    await interaction.followup.send(usage)

#runs a shell command on the server
@bot.tree.command(name="run", description="Run a shell command on the server")
@app_commands.describe(command="The shell command to run")
async def run_command_command(interaction: discord.Interaction, command: str, sudo: bool = False):
    await interaction.response.defer()  
    result = await run_command_async(command, sudo)

    MAX_LEN = 1990  
    if len(result) <= MAX_LEN:
        await interaction.followup.send(f"```\n{result}\n```")
    else:
        
        chunks = [result[i:i+MAX_LEN] for i in range(0, len(result), MAX_LEN)]
        for chunk in chunks:
            await interaction.followup.send(f"```\n{chunk}\n```")



"""
SCRIPT COMMANDS
"""

#updates scripts to the 600 chmod do they can be run
@bot.tree.command(name="refreshscripts", description="Refresh scripts")
async def refresh_scripts_command(interaction: discord.Interaction):
    await interaction.response.defer()  
    try:
        await refresh_scripts()  
        await interaction.followup.send("✅ Scripts refreshed successfully.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

#runs a script
@bot.tree.command(name="runscript", description="run a predefined script")
@app_commands.describe(script_name="Name of the script to run")
async def run_script_command(interaction: discord.Interaction, script_name: str, sudo: bool = False):
    await interaction.response.defer() 
    try:
        output = await run_script(script_name, sudo)  
        MAX_LEN = 1990  
        if len(output) <= MAX_LEN:
            await interaction.followup.send(f"```\n{output}\n```")
        else:
            chunks = [output[i:i+MAX_LEN] for i in range(0, len(output), MAX_LEN)]
            for chunk in chunks:
                await interaction.followup.send(f"```\n{chunk}\n```")
    except FileNotFoundError:
        await interaction.followup.send(f"❌ Script '{script_name}' not found.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

#lists available scripts
@bot.tree.command(name="scripts", description="list available scripts")
async def list_scripts_command(interaction: discord.Interaction):
    await interaction.response.defer()  
    try:
        scripts = await list_scripts()
        if scripts:
            await interaction.followup.send(f"Available scripts:\n```\n{scripts}\n```")
        else:
            await interaction.followup.send("No scripts found.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

#deletes a script
@bot.tree.command(name="deletescript", description="Delete a predefined script")
@app_commands.describe(script_name="Name of the script to delete")
async def delete_script_command(interaction: discord.Interaction, script_name: str):
    await interaction.response.defer()  
    try:
        await delete_script(script_name)
        await interaction.followup.send(f"Script '{script_name}' deleted successfully.")
    except FileNotFoundError:
        await interaction.followup.send(f"❌ Script '{script_name}' not found.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

#creates a script
@bot.tree.command(name="createscript", description="Create a predefined script")
@app_commands.describe(script_name="Name of the script to create")
@app_commands.describe(script_content="Content of the script to create")
async def create_script_command(interaction: discord.Interaction, script_name: str, script_content: str):
    await interaction.response.defer()  
    try:
        await create_script(script_name, script_content)
        await interaction.followup.send(f"Script '{script_name}' created successfully.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")   

#runs a update script
@bot.tree.command(name="update", description="run a update script")
async def run_script_command(interaction: discord.Interaction):
    await interaction.response.defer() 
    try:
        script = "update.sh"
        output = await run_script(script, True)  
        MAX_LEN = 1990  
        if len(output) <= MAX_LEN:
            await interaction.followup.send(f"```\n{output}\n```")
        else:
            chunks = [output[i:i+MAX_LEN] for i in range(0, len(output), MAX_LEN)]
            for chunk in chunks:
                await interaction.followup.send(f"```\n{chunk}\n```")
  
    except FileNotFoundError:
        await interaction.followup.send(f"❌ Script '{script}' not found. Run /setup first to setup the bot and create the script.")
    except Exception as e:
        await interaction.followup.send(f"❌ An error occurred: {e}")

# Run the bot
bot.run(token)
