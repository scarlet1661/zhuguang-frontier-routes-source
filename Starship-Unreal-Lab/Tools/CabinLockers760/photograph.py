from observe import normal_entry, photos

if __name__=="__main__":
    for height in (720,1080):
        for state in ("before","after"):
            photos(state,height)
    normal_entry()

