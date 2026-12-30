<p align="center">
  <img src="docs/images/wlapp.ico" alt="WL Logo" width="150" />
</p>
<h1 align="center">WayLauncher</h1>
<h3 align="center">A new way to experience Minecraft.</h3>  
<br>
Hello! I'm Grim, I've been working on a side hobby called **WayLauncher**

It is a small work-in-progress MC Launcher heavily inspired by Prism Launcher.

Currently, the plans are:
- [x] Multi Version Support
- [ ] Full mod support, with built in downloading from CurseForge and Modrinth
- [ ] Live On-The-Go skin changing built into the launcher.
- [ ] Quick and simple server setup with instructions, so you can bring your friends along for the fun.
- [ ] Integration with LunaHost API, to allow you to control your external servers if your through them.*
- [x] Several Installations in one spot, Never need another client again!
- [ ] Template modlist, Got mods you use in every pack? Make a template, and the launcher will try to find the mods for each new install, so long as you agree when it asks!
- [ ] Full migration support from launchers like; Prism, CurseForge & Modrinth

<sub>* - Only for LunaHost customers, find out more at https://lunahost.uk/</sub>
> [!CAUTION]
> Discord Rich Presence doesnt seem to work with Phoenix right now  
> This block will be removed once it does.

## Installation
Theres two ways to install;

### Official Release (Windows & Linux)
Check the [latest release](https://github.com/GrimGamer9/waylauncher/releases/latest) to find a packaged Setup File for Windows, and a packaged tar.gz for Linux.  
It comes bundled with updates automatically, otherwise its the same as building from source
> [!NOTE]
> Windows may show "Windows protected your PC" because WayLauncher isn't code-signed yet.
> If you downloaded it from this repo's Releases page, click More info, then Run anyway.

> [!IMPORTANT]
> Linux is buggy, you may get a SSL Certificates error.  
> I'm unsure how to fix that globally right now, so googles your best friend.  
> Moment you get that working, the app should work fine

### Building from Source (Mac)
> [!WARNING]
> Whilst it is *usually* safe to build and run from source, it is still highly recommended to use the official setup EXE found in the [latest release](https://github.com/GrimGamer9/waylauncher/releases/latest) if your OS is compatible.  
> Mac support and installer will come soon.

Run
```
git clone https://github.com/GrimGamer9/waylauncher
```
in a terminal with Git installed to clone the repository, 

Then from there, with Python 3.15+ installed on your system, from the root directory of the clone, run
```
py gui.py
```
That will boot the app in full functioning glory  
The source does not supply a executable for Mac nor Linux to boot `gui.py` from, you will have to make that yourself.

## Disclosure on AI usage
AI was used as a tool during creation, It helped debug errors, and also taught me to use most of the new Python I had to learn. <sub>(Except for Tkinter, That was my personal hell)</sub>  
AI had no contribution to the Icon art, GUI or creative design process, The code it self is 95% my code, with a small amount of AI code that was extensively looked over to make sure it was stable, usable and trustable.  
***AI is a tool. Not a developer nor a team member. Don't make it do your job for you.***  
  

<sub>NOT AN OFFICIAL MINECRAFT PRODUCT.  
NOT APPROVED BY OR ASSOCIATED WITH MOJANG OR MICROSOFT.</sub>
