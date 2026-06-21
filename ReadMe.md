To use:
  Get Clone FP-Stalker Github repository into this directory
  Install dependencies as a virtual environment named venv
  Upload FP-Stalker database to local MariaDB database  
    edit db config file to match your version but table name MUST BE extensionDataScheme
  run setup_pools.py to build the attribute attribute pools
  build a config json file in the same format as the rest, and place it into configs directory
    Every config file in that directory will be put through the full pipeline, so only include what you want to test
  ./run.sh
  
