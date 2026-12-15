#!/bin/bash
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/nemo/actions

printf '#!/bin/bash\nexec python3 "$HOME/speed_reader/reader.py" "$@"\n' > ~/.local/bin/speedreader
chmod +x ~/.local/bin/speedreader

printf '[Desktop Entry]\nName=Speed Reader\nExec=%s/.local/bin/speedreader %%f\nIcon=accessories-dictionary\nTerminal=false\nType=Application\nCategories=Office;Utility;\n' "$HOME" > ~/.local/share/applications/speedreader.desktop

printf '[Nemo Action]\nName=Open with Speed Reader\nExec=%s/.local/bin/speedreader "%%F"\nIcon-Name=accessories-dictionary\nSelection=s\nExtensions=txt;md;epub;pdf;docx;html;\n' "$HOME" > ~/.local/share/nemo/actions/speedreader.nemo_action

echo "All done!"

