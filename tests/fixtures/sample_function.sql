CREATE OR REPLACE FUNCTION get_employee_bonus(
    p_emp_id IN NUMBER
) RETURN NUMBER IS
    v_salary    NUMBER;
    v_bonus     NUMBER;
    v_dept      VARCHAR2(50);
BEGIN
    SELECT salary, department_name
    INTO v_salary, v_dept
    FROM employees e
    JOIN departments d ON e.department_id = d.department_id
    WHERE e.employee_id = p_emp_id;

    CASE v_dept
        WHEN 'Sales' THEN v_bonus := v_salary * 0.15;
        WHEN 'Engineering' THEN v_bonus := v_salary * 0.10;
        ELSE v_bonus := v_salary * 0.05;
    END CASE;

    RETURN v_bonus;
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RETURN 0;
END get_employee_bonus;
/
