import sys
import pkg_resources

print("=== Python Version ===")
print(sys.version)

print("\n=== All Installed Packages ===")
for dist in pkg_resources.working_set:
    print(f"{dist.project_name}=={dist.version}")