import logging
import yaml
import os
from loguru import logger

# Starting at working directory
CONFIG_PATH = 'config.yaml'

def get_logger(): 
    return logger

def load_config():
        try:
            if os.path.isfile('/'.join([os.getcwd() , CONFIG_PATH])):
                config_path_cwd = '/'.join([os.getcwd() , CONFIG_PATH])
                with open(config_path_cwd, "r") as file:
                    config = yaml.safe_load(file)
                    return config
        except FileNotFoundError as e:
            raise e
        except yaml.YAMLError as e:
            raise Exception(f"Error parsing YAML file: {e}")

def get_data_dir():
     config = load_config()
     return os.path.expandvars(config['paths']['data'])

def get_qdrant_host():
    config = load_config()
    return os.path.expandvars(config['urls']['qdrant-host'])

def get_config_value(config, *keys):
    path_dict = config
    for key in keys:
        path_dict = path_dict[key]
    return os.path.expandvars(path_dict)
    