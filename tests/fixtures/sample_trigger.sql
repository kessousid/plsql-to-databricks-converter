CREATE OR REPLACE TRIGGER audit_employee_changes
AFTER INSERT OR UPDATE OR DELETE ON employees
FOR EACH ROW
BEGIN
    IF INSERTING THEN
        INSERT INTO employee_audit (action, employee_id, change_date)
        VALUES ('INSERT', :NEW.employee_id, SYSDATE);
    ELSIF UPDATING THEN
        INSERT INTO employee_audit (action, employee_id, old_salary, new_salary, change_date)
        VALUES ('UPDATE', :OLD.employee_id, :OLD.salary, :NEW.salary, SYSDATE);
    ELSIF DELETING THEN
        INSERT INTO employee_audit (action, employee_id, change_date)
        VALUES ('DELETE', :OLD.employee_id, SYSDATE);
    END IF;
END audit_employee_changes;
/
