"""Local Windows launcher for the installed SG3 module."""
import os
import subprocess
import sys
from pathlib import Path

MODULE=Path(__file__).resolve().parents[1]
PROJECT=MODULE


def run(*args):
    result=subprocess.run([sys.executable,*args],cwd=MODULE)
    print('\nCompleted.' if result.returncode==0 else '\nThis action failed. Read the message above; other menu options remain available.')


def open_folder(path):
    path.mkdir(parents=True,exist_ok=True)
    os.startfile(str(path))


def main():
    os.chdir(MODULE)
    while True:
        print('''
============================================================
   SG3 STUDENT FACE RECOGNITION - Windows deployment
============================================================
1  Run the complete SFace placeholder demonstration
2  Enroll a student using the webcam (press S for 5 samples)
3  Start live student recognition (press Q in preview to stop)
4  Recognize a photo, image folder, or video
5  Open saved results
6  Open presentation and deployment documents
7  Run verification tests
0  Exit

Placeholder results are execution checks, not face accuracy.
Enroll students with option 2 before using options 3 or 4.
''')
        try:
            choice=input('Choose an option: ').strip()
            if choice=='0':
                return
            if choice=='1':
                run('scripts/placeholder_demo.py')
            elif choice=='2':
                identity=input('Student ID (e.g. S001; use only agreed participant data): ').strip()
                if identity:
                    run('scripts/enroll_camera.py','--student-id',identity)
            elif choice in ('3','4'):
                if not (MODULE/'galleries/sface.json').is_file():
                    print('No real student gallery exists yet. Use option 2 to enroll a student first.')
                    continue
                source='0' if choice=='3' else input('Paste the full file or image-folder path: ').strip().strip('"')
                if source:
                    run('scripts/demo.py','--gallery','galleries/sface.json','--source',source,'--show',
                        '--max-frames','100000','--output','results/demo')
            elif choice=='5':
                open_folder(MODULE/'results')
            elif choice=='6':
                open_folder(PROJECT/'docs')
            elif choice=='7':
                run('-m','unittest','discover','-s','tests','-v')
            else:
                print('Enter a number from 0 to 7.')
        except KeyboardInterrupt:
            print('\nAction interrupted; returning to menu.')
        except Exception as error:
            print(f'Unable to complete this action: {error}')


if __name__=='__main__':
    main()
