from launcher.installation import Install, library

answer = input("Save or Load? ")
if answer == "save":
    install = Install("id1", "1.21.1", "Fuckme", "6G", "C:\\righthere\\java.exe")
    install2 = Install("id2", "1.7", "shit")

    print(install.get_ram(), install.get_java())
    print(install2.get_ram(), install2.get_java())

    install.save(library / f"{install.install_id}.json")
    install2.save(library / f"{install2.install_id}.json")

else:
    for json_file in library.glob("*.json"):
        print(json_file.name)
        loaded = Install.load(json_file)
        print(loaded.name, loaded.get_ram())