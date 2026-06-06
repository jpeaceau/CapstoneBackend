import os
import glob
import re
import logging

log = logging.getLogger(__name__)

def update_pbip_connectivity():
    """
    Finds .pbip files in the current directory and updates ONLY the 'ProjectRoot' 
    parameter value to the current absolute path. No other code is touched.
    """
    try:
        root_path = os.getcwd()
        # Use forward slashes for the parameter value as they are most reliable in M-code
        normalized_root = root_path.replace("\\", "/")
        if not normalized_root.endswith("/"):
            normalized_root += "/"
            
        pbip_files = glob.glob("*.pbip")
        if not pbip_files:
            log.debug("No .pbip files found to update.")
            return

        for pbip_file in pbip_files:
            pbip_name = os.path.splitext(pbip_file)[0]
            semantic_model_dir = os.path.join(root_path, f"{pbip_name}.SemanticModel", "definition")
            
            if not os.path.exists(semantic_model_dir):
                continue

            # Check TMDL files
            tmdl_files = glob.glob(os.path.join(semantic_model_dir, "**", "*.tmdl"), recursive=True)
            
            found = False
            updated = False
            for tmdl_file in tmdl_files:
                with open(tmdl_file, "r", encoding="utf-8") as f:
                    content = f.read()

                # Regex to find 'expression ProjectRoot = "..."'
                # We ONLY capture the value inside the quotes to be extremely surgical.
                pattern = r'(expression\s+ProjectRoot\s*=\s*")([^"]+)(")'
                
                if re.search(pattern, content):
                    found = True
                    new_content = re.sub(pattern, rf'\1{normalized_root}\3', content)
                    
                    if content != new_content:
                        with open(tmdl_file, "w", encoding="utf-8") as f:
                            f.write(new_content)
                        log.info(f"Updated {os.path.basename(tmdl_file)}: ProjectRoot synchronized.")
                        updated = True
            
            if not found:
                log.warning(f"Could not find 'ProjectRoot' parameter in {pbip_name} metadata.")
            elif not updated:
                log.debug(f"ProjectRoot in {pbip_name} is already up to date.")
                
    except Exception as e:
        log.error(f"Failed to update Power BI connectivity: {e}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    update_pbip_connectivity()
