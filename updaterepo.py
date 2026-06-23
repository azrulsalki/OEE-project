#update github repository
import os

def update_repo():
    os.system("git add .")
    os.system('git commit -m "update repository"')
    os.system("git push origin main")


update_repo()
