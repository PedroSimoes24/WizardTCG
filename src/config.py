import yaml


class Config:
    def __init__(self, config_file):
        with open(config_file, "r") as f:
            config = yaml.safe_load(f)
            self.language = config["language"]
            self.wishlists = config["wishlists"]
            self.sellers = config["sellers"]

    # i want this to be the visual representation of the class
    def __str__(self):
        
        return f"Language: {self.language}\nWishlists: {self.wishlists}\nSellers: {self.sellers}"
    