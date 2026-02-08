CREATE OR REPLACE PROCEDURE update_employee_salary(
    p_emp_id    IN  NUMBER,
    p_new_sal   IN  NUMBER,
    p_status    OUT VARCHAR2
) IS
    v_old_sal   NUMBER;
    v_dept_id   NUMBER;
    e_invalid_salary EXCEPTION;
BEGIN
    -- Get current salary
    SELECT salary, department_id
    INTO v_old_sal, v_dept_id
    FROM employees
    WHERE employee_id = p_emp_id;

    IF p_new_sal < 0 THEN
        RAISE e_invalid_salary;
    END IF;

    IF p_new_sal > v_old_sal * 2 THEN
        DBMS_OUTPUT.PUT_LINE('Warning: salary increase exceeds 100%');
    END IF;

    UPDATE employees
    SET salary = p_new_sal
    WHERE employee_id = p_emp_id;

    COMMIT;
    p_status := 'SUCCESS';

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        p_status := 'Employee not found: ' || TO_CHAR(p_emp_id);
    WHEN e_invalid_salary THEN
        p_status := 'Invalid salary value';
    WHEN OTHERS THEN
        ROLLBACK;
        p_status := 'Error: ' || SQLERRM;
END update_employee_salary;
/
